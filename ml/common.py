"""Strict local manifests and safe image decoding shared by the tools."""

import hashlib
import json
import re
import warnings
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
CLASS_MAP = json.loads((ROOT / "class_map.json").read_text())
LOCK = json.loads((ROOT / "models.lock.json").read_text())
CANDIDATES = tuple(CLASS_MAP["release_candidates"])
LABELS = {*CANDIDATES, "early_blight", "late_blight", "unknown", "unhealthy"}
SPLITS = {"calibration", "smoke", "final"}
REQUIRED = {
    "sample_id",
    "relative_path",
    "source_id",
    "source_version",
    "source_label",
    "evaluation_label",
    "group_id",
    "split",
    "sha256",
    "licence_url",
}
Image.MAX_IMAGE_PIXELS = 12_000_000


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical(label):
    return CLASS_MAP["aliases"].get(label, "unknown")


def image_path(root, relative):
    root = Path(root).resolve()
    path = (root / relative).resolve()
    if Path(relative).is_absolute() or not path.is_relative_to(root):
        raise ValueError("Image path escapes data root")
    if not path.is_file():
        raise ValueError(f"Image unavailable: {relative}")
    return path


def decode(path):
    if Path(path).stat().st_size > 5 * 1024 * 1024:
        raise ValueError("Image exceeds 5 MiB")
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with Image.open(path) as im:
            if im.format not in {"JPEG", "PNG", "WEBP"} or getattr(im, "n_frames", 1) != 1:
                raise ValueError("Unsupported or animated image")
            if im.width * im.height > 12_000_000:
                raise ValueError("Image exceeds 12 megapixels")
            if min(im.size) < 256:
                raise ValueError("Image short edge below 256 pixels")
            im.load()
            clean = ImageOps.exif_transpose(im).convert("RGB")
            clean.info.clear()
            return clean


def manifests(paths, root, check_images=True):
    rows, ids = [], set()
    for file in paths:
        for line_no, line in enumerate(Path(file).read_text().splitlines(), 1):
            if not line.strip():
                continue
            row = json.loads(line)
            if set(row) != REQUIRED or any(not isinstance(v, str) or not v for v in row.values()):
                raise ValueError(f"{file}:{line_no}: expected exactly {sorted(REQUIRED)}")
            if row["sample_id"] in ids:
                raise ValueError("Duplicate sample_id")
            ids.add(row["sample_id"])
            if row["split"] not in SPLITS or row["evaluation_label"] not in LABELS:
                raise ValueError("Invalid split or evaluation_label")
            if not re.fullmatch(r"[a-f0-9]{64}", row["sha256"]):
                raise ValueError("sha256 must be lowercase 64-digit hex")
            if not row["licence_url"].startswith("https://"):
                raise ValueError("An HTTPS licence/provenance URL is required")
            label = canonical(row["source_label"])
            if (
                row["evaluation_label"] in {*CANDIDATES, "early_blight", "late_blight"}
                and label != row["evaluation_label"]
            ):
                raise ValueError("Specific evaluation label has no approved source-label mapping")
            path = image_path(root, row["relative_path"])
            if digest(path) != row["sha256"]:
                raise ValueError(f"Checksum mismatch: {row['sample_id']}")
            if check_images:
                decode(path).close()
            rows.append(row)
    if not rows:
        raise ValueError("Manifest has no samples; benchmark NOT RUN")
    return rows


def fingerprint(rows):
    # Excludes local paths; binds exact samples, labels, groups, and provenance.
    fields = REQUIRED - {"relative_path"}
    payload = [
        {k: row[k] for k in sorted(fields)} for row in sorted(rows, key=lambda r: r["sample_id"])
    ]
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
