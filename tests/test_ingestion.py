"""Synthetic archive fixtures test safety only, never field accuracy."""

import stat
import zipfile

import pytest

from ml.ingest import extract, inspect, preflight, safe_name


@pytest.mark.parametrize("name", ["../escape.jpg", "/absolute.jpg", "C:/a.jpg", "a\\b.jpg", ""])
def test_archive_paths_rejected(name):
    with pytest.raises(ValueError, match="Unsafe"):
        safe_name(name)


def test_links_and_unexpected_types_rejected(tmp_path):
    path = tmp_path / "link.zip"
    info = zipfile.ZipInfo("link.jpg")
    info.create_system = 3
    info.external_attr = (stat.S_IFLNK | 0o777) << 16
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(info, "target")
    with pytest.raises(ValueError, match="Links"):
        inspect(path)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("run.exe", "payload")
    with pytest.raises(ValueError, match="Unexpected"):
        inspect(path)


def test_extraction_integrity_original_and_no_overwrite(tmp_path):
    path = tmp_path / "data.zip"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("nested/fixture.txt", b"test fixture")
    original = path.read_bytes()
    result = extract(path, tmp_path / "extracted")
    assert result["expanded_bytes"] == 12
    assert (tmp_path / "extracted/nested/fixture.txt").read_bytes() == b"test fixture"
    assert path.read_bytes() == original
    with pytest.raises(ValueError, match="Destination"):
        extract(path, tmp_path / "extracted")


def test_expansion_and_duplicates_fail_before_extraction():
    e = {"name": "fixture.jpg", "bytes": 1000, "kind": "file", "link": False, "encrypted": False}
    with pytest.raises(ValueError, match="expansion"):
        preflight([e], 1)
    with pytest.raises(ValueError, match="Duplicate"):
        preflight([e, e], 1000)


def test_real_folder_aliases_preserve_semantic_boundaries():
    from ml.common import canonical

    for label in ["Bacteiral Spot", "Bacterial_Spot"]:
        assert canonical(label) == "bacterial_spot"
    assert canonical("Disease_Free") == "healthy_appearance"
    for label in ["Blight_Leaf", "Leaf_Curl", "Yellow_Leaf"]:
        assert canonical(label) == "unknown"


def test_joint_audit_still_decodes_when_manifest_metadata_only(tmp_path):
    import hashlib
    import json

    from ml.audit_data import audit
    from ml.common import manifests

    path = tmp_path / "not-an-image.jpg"
    path.write_text("invalid image bytes")
    row = {
        "sample_id": "invalid",
        "relative_path": path.name,
        "source_id": "test",
        "source_version": "1",
        "source_label": "Healthy",
        "evaluation_label": "healthy_appearance",
        "group_id": "test",
        "split": "smoke",
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "licence_url": "https://example.invalid/test-only",
    }
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text(json.dumps(row))
    rows = manifests([manifest], tmp_path, check_images=False)
    with pytest.raises(OSError):
        audit(rows, tmp_path)
