"""Synthetic test fixtures exercise tooling, never agricultural performance."""

import hashlib
import json

import numpy as np
import pytest
from PIL import Image

from ml.audit_data import audit
from ml.common import LOCK, canonical, decode, fingerprint, image_path, manifests
from ml.metrics import summarize
from ml.policy import calibrate, decide


def fixture_image(tmp_path, name="fixture.png", seed=0):
    path = tmp_path / name
    Image.fromarray(
        np.random.default_rng(seed).integers(0, 256, (280, 360, 3), dtype=np.uint8)
    ).save(path)
    return path


def row(path, sample="one", split="calibration"):
    return {
        "sample_id": sample,
        "relative_path": path.name,
        "source_id": "synthetic-test-only",
        "source_version": "1",
        "source_label": "Healthy",
        "evaluation_label": "healthy_appearance",
        "group_id": sample,
        "split": split,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "licence_url": "https://example.invalid/test-fixture-not-field-data",
    }


def test_labels_are_full_and_ordered():
    labels = LOCK["models"]["resnet"]["labels"]
    assert len(labels) == 38
    assert labels[28] == "Tomato___Bacterial_spot"
    assert labels[37] == "Tomato___healthy"
    assert len(LOCK["models"]["convnext"]["labels"]) == 13


@pytest.mark.parametrize("label", ["Blight Leaf", "Yellow Leaf", "Leaf Curl", "Diseased", "D"])
def test_ambiguous_never_maps(label):
    assert canonical(label) == "unknown"


def test_no_policy_and_other_crop_abstain():
    labels = LOCK["models"]["resnet"]["labels"]
    scores = [0.0] * len(labels)
    scores[-1] = 1
    assert decide(scores, labels, "resnet") == ("unknown", "policy_not_validated")
    scores[-1], scores[0] = 0, 1
    assert decide(scores, labels, "resnet") == ("unknown", "crop_mismatch")


def test_path_traversal_and_symlink(tmp_path):
    p = fixture_image(tmp_path)
    root = tmp_path / "root"
    root.mkdir()
    (root / "link.png").symlink_to(p)
    for value in ["../fixture.png", str(p), "link.png"]:
        with pytest.raises(ValueError, match="escapes"):
            image_path(root, value)


def test_manifest_mapping_and_checksum(tmp_path):
    p = fixture_image(tmp_path)
    data = row(p)
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text(json.dumps(data) + "\n")
    assert manifests([manifest], tmp_path) == [data]
    data["source_label"] = "Blight Leaf"
    manifest.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="mapping"):
        manifests([manifest], tmp_path)
    data["source_label"] = "Healthy"
    data["sha256"] = "0" * 64
    manifest.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="Checksum"):
        manifests([manifest], tmp_path)


def test_duplicates_groups_and_near_duplicates(tmp_path):
    a = fixture_image(tmp_path)
    b = fixture_image(tmp_path, "second.png", seed=2)
    first, second = row(a), row(b, "two", "final")
    second["group_id"] = first["group_id"]
    result = audit([first, second], tmp_path)
    assert not result["passed"]
    assert result["pairs_requiring_review"][0]["same_capture_group"]
    second = row(a, "two", "smoke")
    assert audit([first, second], tmp_path)["pairs_requiring_review"][0]["exact_duplicate"]


def test_safe_decode_non_square_orientation_and_animation(tmp_path):
    p = fixture_image(tmp_path)
    with decode(p) as im:
        assert im.size == (360, 280)
        assert im.mode == "RGB" and not im.info
    tiny = tmp_path / "small.png"
    Image.new("RGB", (255, 400)).save(tiny)
    with pytest.raises(ValueError, match="short edge"):
        decode(tiny)
    bad = tmp_path / "fake.jpg"
    bad.write_text("not an image")
    with pytest.raises(OSError):
        decode(bad)
    animated = tmp_path / "animated.webp"
    Image.new("RGB", (300, 300), "red").save(
        animated, save_all=True, append_images=[Image.new("RGB", (300, 300), "blue")], duration=100
    )
    with pytest.raises(ValueError, match="animated"):
        decode(animated)


def test_calibration_does_not_enable_release_or_small_samples():
    labels = LOCK["models"]["convnext"]["labels"]
    scores = [0.0] * len(labels)
    scores[0] = 0.95
    scores[3] = 0.05
    records = [{"truth": "bacterial_spot", "scores": scores} for _ in range(20)]
    policy = calibrate(records[:2], labels, "convnext", "test-fingerprint")
    assert not policy["rules"] and not policy["release_approved"]
    negative_scores = [0.0] * len(labels)
    negative_scores[3] = 1.0
    records += [{"truth": "healthy_appearance", "scores": negative_scores} for _ in range(20)]
    policy = calibrate(records, labels, "convnext", "test-fingerprint")
    assert decide(scores, labels, "convnext", policy)[0] == "bacterial_spot"
    assert not policy["release_approved"]
    policy["revision"] = "wrong"
    with pytest.raises(ValueError, match="Policy"):
        decide(scores, labels, "convnext", policy)


def test_metrics_count_errors_abstentions_and_zero_denominators():
    records = [
        {
            "truth": "bacterial_spot",
            "prediction": "unknown",
            "raw_prediction": "bacterial_spot",
            "source_id": "a",
        },
        {
            "truth": "early_blight",
            "prediction": "healthy_appearance",
            "raw_prediction": "healthy_appearance",
            "source_id": "a",
        },
        {
            "truth": "unknown",
            "prediction": "bacterial_spot",
            "raw_prediction": "bacterial_spot",
            "source_id": "b",
        },
    ]
    metrics = summarize(records)
    assert metrics["coverage"]["denominator"] == 3
    assert metrics["accepted_precision"]["rate"] == 0
    assert metrics["unhealthy_to_healthy"]["rate"] == 0.5
    assert metrics["unsupported_false_acceptance"]["rate"] == 1
    assert metrics["per_class"]["bacterial_spot"]["correct_accepted_recall"]["rate"] == 0
    with pytest.raises(ValueError, match="NOT RUN"):
        summarize([])


def test_fingerprint_binds_labels_not_local_paths(tmp_path):
    r = row(fixture_image(tmp_path))
    changed = dict(r, relative_path="another-root.png")
    assert fingerprint([r]) == fingerprint([changed])
    changed["evaluation_label"] = "unknown"
    assert fingerprint([r]) != fingerprint([changed])


def test_missing_artifacts_fail_without_network(tmp_path):
    from ml.inference import Classifier

    with pytest.raises(ValueError, match="Artifacts unavailable"):
        Classifier("resnet", tmp_path)


def test_downloader_enforces_combined_ceiling_before_network(tmp_path, monkeypatch):
    from ml import fetch_models

    monkeypatch.setitem(fetch_models.LOCK, "combined_weight_limit_bytes", 1)
    monkeypatch.setattr(fetch_models, "request", lambda url: pytest.fail("unexpected network"))
    with pytest.raises(ValueError, match="ceiling"):
        fetch_models.fetch(tmp_path)


def test_downloader_rejects_changed_remote_metadata(tmp_path, monkeypatch):
    import io

    from ml import fetch_models

    tree = [{"path": "config.json", "size": 1, "oid": "wrong"}]
    monkeypatch.setattr(fetch_models, "request", lambda url: io.BytesIO(json.dumps(tree).encode()))
    with pytest.raises(ValueError, match="committed lock"):
        fetch_models.fetch(tmp_path)
    assert not list(tmp_path.rglob("*.safetensors"))


def test_exif_orientation_is_applied_and_removed(tmp_path):
    path = tmp_path / "rotated.jpg"
    exif = Image.Exif()
    exif[274] = 6
    Image.new("RGB", (360, 280)).save(path, exif=exif)
    with decode(path) as im:
        assert im.size == (280, 360)
        assert not im.getexif()


def test_too_large_decoded_image_rejected(tmp_path):
    path = tmp_path / "large.png"
    Image.new("RGB", (4000, 3100)).save(path)
    with pytest.raises((ValueError, Image.DecompressionBombWarning)):
        decode(path)
