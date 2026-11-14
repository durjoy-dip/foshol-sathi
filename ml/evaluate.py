"""Run identical audited inputs through pinned CPU classifiers; no training."""

import argparse
import importlib.metadata
import json
import os
import platform
import resource
import sys
import time
from pathlib import Path

import numpy as np
import psutil

from ml.audit_data import audit
from ml.common import SPLITS, canonical, decode, fingerprint, image_path, manifests, write_json
from ml.inference import Classifier
from ml.metrics import summarize
from ml.policy import calibrate, decide


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode", choices=["calibrate", "evaluate"], required=True)
    p.add_argument("--manifest", required=True)
    p.add_argument(
        "--all-manifests",
        nargs="+",
        required=True,
        help="Include calibration, smoke and final manifests to audit split separation",
    )
    p.add_argument("--data-root", required=True)
    p.add_argument("--model-root", default="models/checkpoints")
    p.add_argument("--models", choices=["resnet", "convnext", "both"], default="both")
    p.add_argument("--policy-dir", default="data/private/policies")
    p.add_argument("--output-dir", default="data/private/results")
    args = p.parse_args()
    # All loading paths below are offline; no implicit model downloads.
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    # The joint audit below decodes all images, including reserved ones for leakage
    # checks only. Hash/schema validation remains enabled here; avoid repeat decode.
    rows = manifests([args.manifest], args.data_root, check_images=False)
    all_rows = manifests(args.all_manifests, args.data_root, check_images=False)
    if {r["split"] for r in all_rows} != SPLITS:
        raise ValueError("Joint audit must include reserved calibration, smoke and final splits")
    if not {r["sample_id"] for r in rows} <= {r["sample_id"] for r in all_rows}:
        raise ValueError("Evaluation manifest is absent from joint split audit")
    lookup = {r["sample_id"]: r for r in all_rows}
    if any(lookup[r["sample_id"]] != r for r in rows):
        raise ValueError("Evaluation manifest differs from joint audit")
    audit_result = audit(all_rows, args.data_root)
    if not audit_result["passed"]:
        write_json(Path(args.output_dir) / "audit-blocked.json", audit_result)
        raise ValueError("Duplicate/group matches require review before evaluation")
    splits = {r["split"] for r in rows}
    if len(splits) != 1 or (args.mode == "calibrate" and splits != {"calibration"}):
        raise ValueError(
            "Calibration requires calibration-only input; evaluation requires one split"
        )
    if args.mode == "evaluate" and splits == {"calibration"}:
        raise ValueError("Use held-out smoke or final inputs for evaluation")
    if splits == {"final"} and args.models == "both":
        raise ValueError("Select one model before opening final holdout")
    names = ["resnet", "convnext"] if args.models == "both" else [args.models]
    for name in names:
        model = Classifier(name, args.model_root)
        policy_path = Path(args.policy_dir) / f"{name}.json"
        policy = (
            json.loads(policy_path.read_text())
            if policy_path.exists() and args.mode == "evaluate"
            else None
        )
        if policy and policy.get("calibration_fingerprint") != fingerprint(
            [r for r in all_rows if r["split"] == "calibration"]
        ):
            raise ValueError("Policy calibration manifest differs from audited calibration split")
        if splits == {"final"} and policy is None:
            raise ValueError("Final holdout requires a frozen research policy")
        if splits == {"final"}:
            marker = Path(args.output_dir) / f"{name}-final-opened.json"
            marker.parent.mkdir(parents=True, exist_ok=True)
            with marker.open("x") as f:
                json.dump(
                    {
                        "manifest": fingerprint(rows),
                        "policy": policy["id"],
                        "note": "Holdout consumed even if this run fails; do not tune/retest.",
                    },
                    f,
                )
        records = []
        for row in rows:
            started = time.perf_counter()
            with decode(image_path(args.data_root, row["relative_path"])) as im:
                result = model.predict(im)
            prediction, reason = decide(result["scores"], model.labels, name, policy)
            raw_index = int(np.argmax(result["scores"]))
            records.append(
                {
                    "sample_id": row["sample_id"],
                    "source_id": row["source_id"],
                    "source_label": row["source_label"],
                    "sha256": row["sha256"],
                    "group_id": row["group_id"],
                    "truth": row["evaluation_label"],
                    "raw_label": model.labels[raw_index],
                    "raw_prediction": canonical(model.labels[raw_index]),
                    "prediction": prediction,
                    "reason": reason,
                    **result,
                    "request_seconds": time.perf_counter() - started,
                }
            )
        if args.mode == "calibrate":
            policy = calibrate(records, model.labels, name, fingerprint(rows))
            write_json(policy_path, policy)
            for r in records:
                r["prediction"], r["reason"] = decide(r["scores"], model.labels, name, policy)
        warm = [r["seconds"] for r in records[1:]]
        output = {
            "status": "MEASURED_RESEARCH_ONLY",
            "mode": args.mode,
            "split": next(iter(splits)),
            "model": name,
            "revision": model.spec["revision"],
            "manifest_fingerprint": fingerprint(rows),
            "labels": model.labels,
            "preprocessing": model.transform_description,
            "policy_id": policy["id"] if policy else None,
            "release_approved": False,
            "model_load_seconds": model.load_seconds,
            "first_inference_seconds": records[0]["seconds"],
            "warm_p50_seconds": float(np.percentile(warm, 50)) if warm else None,
            "warm_p95_seconds": float(np.percentile(warm, 95)) if warm else None,
            "peak_process_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
            "rss_note": "Linux process lifetime high-water mark; includes earlier models in --models both.",
            "environment": {
                "python": sys.version,
                "platform": platform.platform(),
                "logical_cpus": psutil.cpu_count(),
                "torch_threads": 2,
                "packages": {
                    package: importlib.metadata.version(package)
                    for package in [
                        "torch",
                        "torchvision",
                        "timm",
                        "transformers",
                        "safetensors",
                        "pillow",
                        "numpy",
                        "imagehash",
                        "psutil",
                    ]
                },
            },
            "metrics": summarize(records),
            "records": records,
            "limits": [
                "No automatic release approval",
                "No crop screen for ConvNeXt yet",
                "No evaluated image-quality gate beyond format and dimensions",
                "Unknown pretrained-training overlap",
            ],
        }
        destination = Path(args.output_dir) / f"{name}-{args.mode}-{next(iter(splits))}.json"
        if splits == {"final"} and destination.exists():
            raise ValueError(
                "Final report already exists; do not silently overwrite holdout evidence"
            )
        write_json(destination, output)
        print(
            json.dumps(
                {"report": str(destination), "samples": len(records), "release_approved": False}
            )
        )
        del model


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError) as e:
        print(f"NOT RUN / INCOMPLETE: {e}", file=sys.stderr)
        raise SystemExit(2)
