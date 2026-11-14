"""Publish measured field-screen artifacts without exposing image bytes."""

import collections
import json
import shutil
from pathlib import Path

import numpy as np

from ml.common import digest, write_json
from ml.metrics import proportion


def main():
    local, public = Path("data/private/phase3"), Path("reports/phase3")
    public.mkdir(parents=True, exist_ok=True)
    inventory = json.loads((local / "inventory.json").read_text())
    split = json.loads(Path("data/manifests/phase3/split-summary.json").read_text())
    summary = {
        "date": "2026-11-15",
        "decision": "PIVOT_TO_ADVISORY_FIRST_CROP_GUARDIAN",
        "release_approved": False,
        "enabled_diagnostic_conditions": [],
        "source_version_evidence": "User-attested Mendeley v1; local counts agree; no embedded DOI or publisher hash in archives",
        "acquisitions": [],
        "datasets": {},
        "models": {},
        "split": split,
        "split_audit": json.loads((local / "split-audit.json").read_text()),
        "limitations": [
            "Dataset labels are not expert-confirmed diagnoses",
            "No unrelated/other-crop negative-control images available",
            "No original capture IDs; hash grouping is not proof of independence",
            "No inference or model selection on reserved final images",
            "Complete upstream model training-photo overlap unknown",
            "Oversized/undersized images excluded, not normalized or declared corrupt",
        ],
    }
    for name in ["archive-a", "archive-b-wrapper", "archive-b-rar"]:
        record = json.loads((local / f"{name}.json").read_text())
        record.pop("entries")
        summary["acquisitions"].append(record)
    for source in ["jttrv2w27r", "74zvtzx9pr"]:
        rows = [r for r in inventory["rows"] if r["source_id"] == source]
        summary["datasets"][source] = {
            "count": len(rows),
            "source_classes": dict(collections.Counter(r["source_label"] for r in rows)),
            "formats": dict(collections.Counter(r.get("format", "header_rejected") for r in rows)),
            "dimensions_min_max": {
                key: [min(r[key] for r in rows if key in r), max(r[key] for r in rows if key in r)]
                for key in ["width", "height"]
            },
            "decode_eligible": sum(not r["decode_error"] for r in rows),
            "decode_rejected": sum(bool(r["decode_error"]) for r in rows),
            "rejections_by_class": dict(
                collections.Counter(r["source_label"] for r in rows if r["decode_error"])
            ),
            "rejection_reasons": dict(
                collections.Counter(
                    r["decode_error"].split(":")[0] for r in rows if r["decode_error"]
                )
            ),
            "non_singleton_group_members": sum(r["group_size"] > 1 for r in rows),
            "split_eligible_singletons": sum(
                not r["decode_error"] and r["group_size"] == 1 for r in rows
            ),
        }
    summary["duplicates"] = {
        "exact_pairs": inventory["exact_duplicate_pairs"],
        "exact_cross_label_pairs": sum(
            p["exact"] and p["label_conflict"] for p in inventory["pairs"]
        ),
        "all_exact_or_phash_pairs": len(inventory["pairs"]),
        "cross_source_detected_pairs": inventory["cross_source_pairs"],
        "scope": "Exact hashes on all originals; pHash only decode-eligible originals",
    }
    for name in ["resnet", "convnext"]:
        report = json.loads((local / name / f"{name}-evaluate-smoke.json").read_text())
        policy = json.loads((local / "policies" / f"{name}.json").read_text())
        r = report["records"]
        output = {
            "revision": report["revision"],
            "manifest_fingerprint": report["manifest_fingerprint"],
            "policy": policy,
            "metrics": report["metrics"],
            "abstention": proportion(sum(x["prediction"] == "unknown" for x in r), len(r)),
            "original_label_confusion": {
                label: dict(
                    collections.Counter(x["raw_label"] for x in r if x["source_label"] == label)
                )
                for label in sorted({x["source_label"] for x in r})
            },
            "timing": {
                k: report[k]
                for k in [
                    "model_load_seconds",
                    "first_inference_seconds",
                    "warm_p50_seconds",
                    "warm_p95_seconds",
                    "peak_process_rss_bytes",
                ]
            },
            "image_to_result_p50_seconds": float(
                np.percentile([x["request_seconds"] for x in r], 50)
            ),
            "image_to_result_p95_seconds": float(
                np.percentile([x["request_seconds"] for x in r], 95)
            ),
            "false_healthy_cases": [
                {
                    "sample_id": x["sample_id"],
                    "source_label": x["source_label"],
                    "raw_label": x["raw_label"],
                    "raw_score": max(x["scores"]),
                }
                for x in r
                if x["prediction"] == "healthy_appearance" and x["truth"] != "healthy_appearance"
            ],
        }
        summary["models"][name] = output
        for stage, suffix in [("calibrate", "calibration"), ("evaluate", "smoke")]:
            path = local / name / f"{name}-{stage}-{suffix}.json"
            shutil.copyfile(path, public / path.name)
        write_json(public / f"{name}-research-policy.json", policy)
    # Ensure identical manifest and no final evaluation artifacts were generated.
    assert len({m["manifest_fingerprint"] for m in summary["models"].values()}) == 1
    assert not list(local.rglob("*final-opened*"))
    summary["artifact_sha256"] = {
        str(p.relative_to(public)): digest(p)
        for p in sorted(public.glob("*.json"))
        if p.name != "summary.json"
    }
    write_json(public / "summary.json", summary)
    print("Published actual field-screen results to reports/phase3; no image bytes copied")


if __name__ == "__main__":
    main()
