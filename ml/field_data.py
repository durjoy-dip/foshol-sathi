"""Audit actual extracted files and conservatively group possible duplicate captures."""

import argparse
import collections
from pathlib import Path

import imagehash
from PIL import Image

from ml.common import decode, digest, write_json

SOURCES = {"jttrv2w27r": "jttrv2w27r-v1", "74zvtzx9pr": "74zvtzx9pr-v1"}


def inventory(root, output):
    root = Path(root)
    rows = []
    for source, directory in SOURCES.items():
        for path in sorted((root / directory).rglob("*")):
            if not path.is_file():
                continue
            row = {
                "source_id": source,
                "source_version": "1",
                "source_label": path.parent.name,
                "relative_path": str(path.relative_to(root)),
                "bytes": path.stat().st_size,
                "sha256": digest(path),
                "decode_error": None,
                "phash": None,
            }
            try:
                # Read bounded headers for oversized originals without relaxing the
                # shared decoder's 12 MP upload/inference limit or loading pixels.
                old_limit = Image.MAX_IMAGE_PIXELS
                try:
                    Image.MAX_IMAGE_PIXELS = 64_000_000
                    with Image.open(path) as im:
                        row.update(format=im.format, width=im.width, height=im.height)
                finally:
                    Image.MAX_IMAGE_PIXELS = old_limit
                with decode(path) as im:
                    row["phash"] = str(imagehash.phash(im))
            except (
                OSError,
                ValueError,
                Image.DecompressionBombError,
                Image.DecompressionBombWarning,
            ) as e:
                row["decode_error"] = f"{type(e).__name__}: {e}"
            rows.append(row)
    if not rows:
        raise ValueError("No actual extracted files found")
    parent = list(range(len(rows)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    pairs = []
    for i, a in enumerate(rows):
        ah = int(a["phash"], 16) if a["phash"] else None
        for j in range(i):
            b = rows[j]
            distance = (
                (ah ^ int(b["phash"], 16)).bit_count() if ah is not None and b["phash"] else None
            )
            exact = a["sha256"] == b["sha256"]
            if exact or (distance is not None and distance <= 6):
                parent[find(i)] = find(j)
                pairs.append(
                    {
                        "a": a["relative_path"],
                        "b": b["relative_path"],
                        "exact": exact,
                        "phash_distance": distance,
                        "cross_source": a["source_id"] != b["source_id"],
                        "label_conflict": a["source_label"] != b["source_label"],
                    }
                )
    groups = collections.defaultdict(list)
    for i, row in enumerate(rows):
        groups[find(i)].append(row)
    for members in groups.values():
        group = min(r["sha256"] for r in members)
        for row in members:
            row["group_id"] = "possible-capture-" + group[:20]
            row["group_size"] = len(members)
    result = {
        "rows": rows,
        "pairs": pairs,
        "grouping": "Connected components of SHA256 equality or pHash Hamming <=6; possible captures, not verified capture IDs",
        "counts": {
            source: dict(
                collections.Counter(r["source_label"] for r in rows if r["source_id"] == source)
            )
            for source in SOURCES
        },
        "decode_rejected": sum(bool(r["decode_error"]) for r in rows),
        "exact_duplicate_pairs": sum(p["exact"] for p in pairs),
        "cross_source_pairs": sum(p["cross_source"] for p in pairs),
    }
    write_json(output, result)
    print({k: v for k, v in result.items() if k not in {"rows", "pairs"}})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data-root", default="data/raw")
    p.add_argument("--output", default="data/private/phase3/inventory.json")
    args = p.parse_args()
    inventory(args.data_root, args.output)


if __name__ == "__main__":
    main()
