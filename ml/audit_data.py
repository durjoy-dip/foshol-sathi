"""Audit all three splits together before model selection or calibration."""

import argparse
import json

import imagehash

from ml.common import decode, image_path, manifests, write_json


def audit(rows, root, distance=6):
    issues, hashes = [], []
    for a in rows:
        with decode(image_path(root, a["relative_path"])) as im:
            phash = int(str(imagehash.phash(im)), 16)
        for b, other in hashes:
            cross = a["split"] != b["split"]
            group = (a["source_id"], a["group_id"]) == (b["source_id"], b["group_id"])
            exact = a["sha256"] == b["sha256"]
            near = (phash ^ other).bit_count() <= distance
            if exact or (cross and group) or near:
                issues.append(
                    {
                        "samples": [b["sample_id"], a["sample_id"]],
                        "cross_split": cross,
                        "same_capture_group": group,
                        "exact_duplicate": exact,
                        "near_duplicate": near,
                        "requires_review": cross or exact,
                    }
                )
        hashes.append((a, phash))
    return {
        "samples": len(rows),
        "pairs_requiring_review": issues,
        "passed": not any(i["requires_review"] for i in issues),
        "note": "Perceptual matches are candidates, not proof. Review capture groups manually.",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", action="append", required=True)
    p.add_argument("--data-root", required=True)
    p.add_argument("--output", default="data/private/audit.json")
    args = p.parse_args()
    # audit() decodes every image; avoid decoding twice without skipping validation.
    result = audit(manifests(args.manifest, args.data_root, check_images=False), args.data_root)
    write_json(args.output, result)
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
