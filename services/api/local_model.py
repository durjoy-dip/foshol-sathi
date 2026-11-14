"""Pinned local text reranker. No images, diagnoses, generation or training."""

import json
import threading
from pathlib import Path

from ml.common import digest

ROOT = Path(__file__).resolve().parents[2]
LOCK = json.loads((ROOT / "content/advisory-model.lock.json").read_text())
MODEL_DIR = ROOT / "models/checkpoints/advisory"
_instance = None
_lock = threading.Lock()

OBSERVATIONS_EN = {
    "spots": "spots on leaves",
    "yellowing": "yellow leaves",
    "curling": "curling leaves",
    "wilting": "wilting plants",
    "waterlogged": "standing water in the field",
    "unsure": "unclear leaf changes",
}
ACTIONS_EN = {
    "drainage": "If water has accumulated, keep drainage channels clear because tomatoes cannot tolerate waterlogging.",
    "wet-foliage": "Avoid handling plants while foliage is wet to reduce splashing and contact spread.",
    "soil-watering": "Avoid overhead watering and direct irrigation water toward the soil instead of splashing leaves.",
    "spacing": "Avoid crowding tomato plants and consult an agricultural professional before removing plants.",
}


def available():
    return all((MODEL_DIR / f["path"]).is_file() for f in LOCK["files"])


def verify():
    import hashlib

    for spec in LOCK["files"]:
        path = MODEL_DIR / spec["path"]
        if path.stat().st_size != spec["size"]:
            raise ValueError("Advisory artifact size mismatch")
        if "lfs" in spec:
            if digest(path) != spec["lfs"]["oid"]:
                raise ValueError("Advisory checkpoint hash mismatch")
        else:
            blob = path.read_bytes()
            if hashlib.sha1(f"blob {len(blob)}\0".encode() + blob).hexdigest() != spec["oid"]:
                raise ValueError("Advisory metadata hash mismatch")


class Reranker:
    def __init__(self):
        verify()
        import torch
        from transformers import PreTrainedTokenizerFast, T5ForConditionalGeneration

        torch.set_num_threads(2)
        self.torch = torch
        self.tokenizer = PreTrainedTokenizerFast(
            tokenizer_file=str(MODEL_DIR / "tokenizer.json"),
            pad_token="<pad>",
            eos_token="</s>",
            unk_token="<unk>",
        )
        self.model = (
            T5ForConditionalGeneration.from_pretrained(
                str(MODEL_DIR), local_files_only=True, use_safetensors=True
            )
            .cpu()
            .eval()
        )

    def rank(self, observations, cards):
        prompt = (
            "Choose a relevant general precaution for a tomato farmer. Do not diagnose. "
            "The farmer reports: "
            + ", ".join(OBSERVATIONS_EN[s] for s in observations)
            + ". Source-backed possible precautions: "
            + " ".join(ACTIONS_EN[c["id"]] for c in cards)
            + " Which precaution is relevant?"
        )
        tokens = self.tokenizer(prompt, return_tensors="pt", truncation=True, max_length=512)
        scores = []
        with self.torch.inference_mode():
            for card in cards:
                labels = self.tokenizer(ACTIONS_EN[card["id"]], return_tensors="pt")["input_ids"]
                loss = float(self.model(**tokens, labels=labels).loss)
                if not self.torch.isfinite(self.torch.tensor(loss)):
                    raise ValueError("Non-finite reranking output")
                scores.append((loss, card))
        return [c for _, c in sorted(scores, key=lambda item: item[0])]


def rank(observations, cards):
    global _instance
    with _lock:
        if _instance is None:
            _instance = Reranker()
        return _instance.rank(observations, cards)


def fetch():
    """Explicit one-model download; never invoked automatically by the API."""
    import hashlib
    import shutil
    import urllib.request

    if sum(f["size"] for f in LOCK["files"]) > LOCK["download_limit_bytes"]:
        raise ValueError("Download budget exceeded")
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(MODEL_DIR).free < LOCK["download_limit_bytes"] + 1024**3:
        raise ValueError("Insufficient disk")
    for spec in LOCK["files"]:
        dest = MODEL_DIR / spec["path"]
        if dest.exists():
            if dest.stat().st_size != spec["size"]:
                raise ValueError("Existing artifact has wrong size; do not overwrite silently")
            continue
        part = dest.with_suffix(dest.suffix + ".part")
        try:
            url = f"https://huggingface.co/{LOCK['repo']}/resolve/{LOCK['revision']}/{spec['path']}"
            with urllib.request.urlopen(url, timeout=60) as response, part.open("wb") as out:
                count = 0
                while chunk := response.read(1024**2):
                    count += len(chunk)
                    if count > spec["size"]:
                        raise ValueError("Artifact exceeded declared size")
                    out.write(chunk)
            if count != spec["size"]:
                raise ValueError("Artifact length mismatch")
            if "lfs" in spec:
                valid = digest(part) == spec["lfs"]["oid"]
            else:
                blob = part.read_bytes()
                valid = (
                    hashlib.sha1(f"blob {len(blob)}\0".encode() + blob).hexdigest() == spec["oid"]
                )
            if not valid:
                raise ValueError("Artifact hash mismatch")
            part.replace(dest)
        finally:
            part.unlink(missing_ok=True)
    verify()
    print("Verified pinned local advisory text model; no disease checkpoints changed")


if __name__ == "__main__":
    fetch()
