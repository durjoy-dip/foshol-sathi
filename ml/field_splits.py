"""Freeze a bounded source-separated feasibility split before any field inference."""

import argparse
import collections
import json
import random
from pathlib import Path

from ml.common import canonical, fingerprint, write_json


def build(inventory_file, destination):
    data = json.loads(Path(inventory_file).read_text())
    # Exclude all detected non-singleton groups, including within-label repeats.
    # This avoids pretending that automated grouping constitutes agronomic review.
    eligible = [r for r in data["rows"] if not r["decode_error"] and r["group_size"] == 1]
    rng = random.Random(20261114)
    eligible.sort(key=lambda r: r["relative_path"])
    rng.shuffle(eligible)
    a = [r for r in eligible if r["source_id"] == "jttrv2w27r"]
    b = [r for r in eligible if r["source_id"] == "74zvtzx9pr"]

    def take(rows, targets):
        selected = []
        for label, count in targets.items():
            pool = [r for r in rows if r["source_label"] == label]
            if len(pool) < count:
                raise ValueError(f"Insufficient eligible groups for {label}: {len(pool)} < {count}")
            selected.extend(pool[:count])
        return selected

    calibration = take(
        a,
        {
            "Bacteiral Spot": 40,
            "Healthy": 40,
            "Early Blight": 20,
            "Late Blight": 20,
            "Leaf Miner Flies": 10,
            "Magnesium Deficiency": 10,
            "Yellow Leaf Curl Virus": 10,
        },
    )
    smoke = take(
        b,
        {
            "Bacterial_Spot": 12,
            "Disease_Free": 12,
            "Blight_Leaf": 6,
            "Fusarium_Wilt": 5,
            "Leaf_Curl": 5,
            "Mosaic_Virus": 5,
            "Septoria_Leaf_Spot": 5,
            "Shot_Hole_Disease": 5,
            "Yellow_Leaf": 5,
        },
    )
    used = {r["sha256"] for r in smoke}
    final = [r for r in b if r["sha256"] not in used]
    target = Path(destination)
    if target.exists():
        raise ValueError("Refusing to overwrite frozen split directory")
    target.mkdir(parents=True)
    summary = {
        "seed": 20261114,
        "independence": "Team calibration source A; smoke/reserved B; pretraining and actual capture independence unknown",
        "exclusions": "All decode/size failures and all non-singleton pHash/SHA256 components",
        "quality_limits": "Smoke restricted to upload-eligible originals; no resized/augmented copies",
        "splits": {},
    }
    for split, rows in [("calibration", calibration), ("smoke", smoke), ("final", final)]:
        manifest = []
        for r in rows:
            label = canonical(r["source_label"])
            # unsupported nonhealthy source folders are not assigned a disease ID.
            if label == "unknown":
                label = "unhealthy"
            manifest.append(
                {
                    k: r[k]
                    for k in [
                        "relative_path",
                        "source_id",
                        "source_version",
                        "source_label",
                        "group_id",
                        "sha256",
                    ]
                }
                | {
                    "sample_id": r["source_id"] + "-" + r["sha256"][:20],
                    "evaluation_label": label,
                    "split": split,
                    "licence_url": "https://creativecommons.org/licenses/by/4.0/",
                }
            )
        (target / f"{split}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in manifest))
        summary["splits"][split] = {
            "count": len(rows),
            "fingerprint": fingerprint(manifest),
            "classes": dict(collections.Counter(r["source_label"] for r in rows)),
        }
    write_json(target / "split-summary.json", summary)
    print(json.dumps(summary, indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inventory", default="data/private/phase3/inventory.json")
    p.add_argument("--destination", default="data/manifests/phase3")
    args = p.parse_args()
    build(args.inventory, args.destination)


if __name__ == "__main__":
    main()
