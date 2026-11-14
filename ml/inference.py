"""Offline-only CPU adapters. Hub code is never executed."""

import json
import time
from pathlib import Path

import numpy as np

from ml.common import LOCK, digest


class Classifier:
    def __init__(self, name, root):
        import torch
        from safetensors.torch import load_file

        started = time.perf_counter()
        self.name, self.spec = name, LOCK["models"][name]
        folder = Path(root) / name
        receipt_path = Path(root) / "artifacts.json"
        if not receipt_path.is_file():
            raise ValueError("Artifacts unavailable: run ml.fetch_models first")
        receipt = json.loads(receipt_path.read_text())[name]
        if receipt["revision"] != self.spec["revision"]:
            raise ValueError("Artifact revision mismatch")
        for file in self.spec["files"]:
            path = folder / file
            if (
                receipt["artifacts"][file] != self.spec["artifacts"][file]
                or not path.is_file()
                or digest(path) != self.spec["artifacts"][file]["sha256"]
            ):
                raise ValueError(f"Missing or changed model artifact: {name}/{file}")
        cfg = json.loads((folder / "config.json").read_text())
        torch.set_num_threads(2)
        self.torch = torch
        if name == "resnet":
            from transformers import AutoImageProcessor, ResNetConfig, ResNetForImageClassification

            self.labels = [cfg["id2label"][str(i)] for i in range(len(cfg["id2label"]))]
            self.model = ResNetForImageClassification(ResNetConfig.from_dict(cfg))
            self.processor = AutoImageProcessor.from_pretrained(
                str(folder), local_files_only=True, trust_remote_code=False, backend="pil"
            )
            self.transform_description = repr(self.processor)
        else:
            import timm

            self.labels = cfg["label_names"]
            self.model = timm.create_model(
                "convnext_small", pretrained=False, num_classes=len(self.labels)
            )
            preprocessing = dict(cfg["pretrained_cfg"])
            preprocessing["input_size"] = [3, 224, 224]
            self.transform = timm.data.create_transform(
                **timm.data.resolve_data_config(preprocessing), is_training=False
            )
            self.transform_description = repr(self.transform)
        if self.labels != self.spec["labels"]:
            raise ValueError("Class ordering differs from pinned label lock")
        self.model.load_state_dict(
            load_file(str(folder / "model.safetensors"), device="cpu"), strict=True
        )
        self.model.float().cpu().eval()
        self.load_seconds = time.perf_counter() - started

    def predict(self, image):
        torch = self.torch
        started = time.perf_counter()
        with torch.inference_mode():
            if self.name == "resnet":
                x = self.processor(images=image, return_tensors="pt")["pixel_values"]
                logits = self.model(pixel_values=x.float()).logits[0]
            else:
                logits = self.model(self.transform(image).unsqueeze(0).float())[0]
            scores = torch.softmax(logits, dim=-1)
        values = logits.tolist()
        if not np.isfinite(values).all():
            raise ValueError("Non-finite model output")
        return {
            "logits": values,
            "scores": scores.tolist(),
            "seconds": time.perf_counter() - started,
        }
