"""Fetch only allowlisted pinned artifacts, with a hard combined weight ceiling."""

import argparse
import hashlib
import json
import shutil
import urllib.request
from pathlib import Path

from ml.common import LOCK, digest, write_json


def request(url):
    return urllib.request.urlopen(
        urllib.request.Request(url, headers={"User-Agent": "Foshol-Sathi-feasibility"}), timeout=60
    )


def fetch(root):
    total = sum(m["expected_weight_bytes"] for m in LOCK["models"].values())
    if total > LOCK["combined_weight_limit_bytes"]:
        raise ValueError("Combined checkpoint ceiling exceeded")
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(root).free < total * 2 + 500_000_000:
        raise ValueError("Insufficient free disk for checkpoint download")
    receipts = {}
    for name, spec in LOCK["models"].items():
        with request(
            f"https://huggingface.co/api/models/{spec['repo']}/tree/{spec['revision']}"
        ) as r:
            tree = json.loads(r.read(500_000))
        entries = {e["path"]: e for e in tree}
        receipt, folder = {}, root / name
        folder.mkdir(exist_ok=True)
        for filename in spec["files"]:
            entry = entries[filename]
            size = entry["size"]
            locked = spec["artifacts"][filename]
            if size != locked["bytes"]:
                raise ValueError("Remote artifact size differs from committed lock")
            if filename.endswith("safetensors"):
                if size != spec["expected_weight_bytes"]:
                    raise ValueError("Unexpected checkpoint size")
                expected = entry["lfs"]["oid"]
                if expected != locked["sha256"]:
                    raise ValueError("Remote weight hash differs from committed lock")
            else:
                if size > 100_000:
                    raise ValueError("Configuration exceeds metadata limit")
                expected = None
            dest = folder / filename
            if not (
                dest.exists() and dest.stat().st_size == size and digest(dest) == locked["sha256"]
            ):
                part = dest.with_suffix(dest.suffix + ".part")
                try:
                    with (
                        request(
                            f"https://huggingface.co/{spec['repo']}/resolve/{spec['revision']}/{filename}"
                        ) as r,
                        part.open("wb") as out,
                    ):
                        count = 0
                        while chunk := r.read(min(1 << 20, size - count + 1)):
                            count += len(chunk)
                            if count > size:
                                raise ValueError("Artifact exceeds declared size")
                            out.write(chunk)
                    if count != size or digest(part) != locked["sha256"]:
                        raise ValueError("Artifact size/hash verification failed")
                    if not expected:
                        # Git blob SHA-1 verifies small configuration artifacts too.
                        blob = part.read_bytes()
                        git_hash = hashlib.sha1(f"blob {len(blob)}\0".encode() + blob).hexdigest()
                        if git_hash != entry["oid"]:
                            raise ValueError("Configuration git-blob hash mismatch")
                    part.replace(dest)
                finally:
                    part.unlink(missing_ok=True)
            receipt[filename] = {"sha256": digest(dest), "bytes": size}
        receipts[name] = {"revision": spec["revision"], "artifacts": receipt}
    write_json(root / "artifacts.json", receipts)
    print(json.dumps(receipts, indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model-root", default="models/checkpoints")
    fetch(p.parse_args().model_root)


if __name__ == "__main__":
    main()
