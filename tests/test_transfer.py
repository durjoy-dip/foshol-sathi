"""Synthetic engineering fixtures only; never field-accuracy evidence."""

import io
import json
import time

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from ml import transfer
from ml.common import digest
from services.api.main import Settings, create_app


def sample(n, label, source=transfer.A):
    return {
        "sha256": f"{n:064x}",
        "group_id": str(n),
        "relative_path": f"{source}/{n}.jpg",
        "source_id": source,
        "source_version": "1",
        "source_label": label,
        "decode_error": None,
        "group_size": 1,
        "bytes": 10,
        "phash": f"{n:016x}",
    }


def test_split_preserves_calibration_and_reserved_without_b_leakage():
    rows = [
        sample(i * 31 + j + 1, label) for i, label in enumerate(transfer.LABELS) for j in range(31)
    ]
    old = {
        "calibration": rows[::31],
        "smoke": [sample(900, "Blight_Leaf", transfer.B)],
        "final": [sample(901, "Disease_Free", transfer.B)],
    }
    inventory = {"rows": rows + old["smoke"] + old["final"], "pairs": []}
    parts = transfer.make_splits(inventory, old)
    assert parts == transfer.make_splits(inventory, old)
    assert all(
        r["source_id"] == transfer.A
        for name in ["train", "validation", "source_test", "calibration"]
        for r in parts[name]
    )
    assert all(r["sha256"] != old["final"][0]["sha256"] for data in parts.values() for r in data)
    assert parts["external_screen"][0]["research_label"] is None  # Blight is not early/late blight.
    assert transfer.audit_metadata(parts, old["final"], inventory)["passed"]


@pytest.mark.parametrize("collision", ["sha256", "group_id", "phash_pair"])
def test_leakage_audit_blocks_cross_partition_match(collision):
    a, b = sample(1, "Healthy"), sample(2, "Healthy")
    inventory = {"pairs": []}
    if collision == "phash_pair":
        inventory["pairs"].append({"a": a["relative_path"], "b": b["relative_path"]})
    else:
        b[collision] = a[collision]
    with pytest.raises(ValueError):
        transfer.audit_metadata({"train": [a], "source_test": [b]}, [], inventory)


def test_metrics_count_wrong_and_rejected_outputs_with_denominators():
    m = transfer.metrics([0, 0, 1, 1], [0, 1, 1, -1])
    assert m["accuracy"]["numerator"] == 2 and m["accuracy"]["denominator"] == 4
    assert m["macro_f1"] == pytest.approx((2 / 3 + 0.5) / 2)
    assert m["per_class"]["Early Blight"]["precision"]["denominator"] == 2
    assert m["confusion_matrix"][1][-1] == 1
    assert m["macro_denominator"] == 2


def test_unsupported_acceptance_counts_as_false_positive():
    m = transfer.metrics([0, -1], [0, 0])
    assert m["per_class"]["Bacteiral Spot"]["precision"]["rate"] == 0.5
    assert m["confusion_matrix"][-1][0] == 1


def test_unknown_rules_and_ood_distance_reject():
    scores = np.array([[0.95, 0.05], [0.95, 0.05]])
    distance = np.array([[0.1, 0.2], [0.9, 0.2]])
    radii = np.array([0.3, 0.3])
    assert transfer.accept(scores, distance, radii, {}).tolist() == [-1, -1]
    rule = {"0": {"score": 0.9, "margin": 0.2}}
    assert transfer.accept(scores, distance, radii, rule).tolist() == [0, -1]
    with pytest.raises(ValueError):
        transfer.accept(scores * np.nan, distance, radii, rule)
    with pytest.raises(ValueError):
        transfer.softmax(np.array([[np.nan, 0]]))


def test_calibration_requires_support_and_precision():
    scores = np.tile([0.95, 0.05, 0, 0, 0, 0, 0], (19, 1))
    assert transfer.fit_rules(np.zeros(19), scores, np.zeros_like(scores), np.ones(7)) == {}
    scores = np.tile([0.95, 0.05, 0, 0, 0, 0, 0], (40, 1))
    assert (
        transfer.fit_rules(np.array([0] * 20 + [1] * 20), scores, np.zeros_like(scores), np.ones(7))
        == {}
    )


def test_reserved_image_blocked_before_any_decode(monkeypatch):
    monkeypatch.setattr(transfer, "load_rows", lambda _: [{"sha256": "reserved"}])
    with pytest.raises(ValueError, match="reserved"):
        transfer.extract([{"sha256": "reserved"}], object(), time.monotonic() + 10)


def test_frozen_manifests_cannot_change(tmp_path, monkeypatch):
    monkeypatch.setattr(transfer, "MANIFESTS", tmp_path)
    path = tmp_path / "train.jsonl"
    path.write_text("original")
    protocol = {"splits": {"train": {"manifest_sha256": digest(path)}}}
    path.write_text("changed")
    with pytest.raises(ValueError, match="manifest changed"):
        transfer.verify_manifests(protocol)


def test_second_evaluation_is_refused_before_model_loading(tmp_path, monkeypatch):
    monkeypatch.setattr(transfer, "PUBLIC", tmp_path)
    monkeypatch.setattr(transfer, "HEAD", tmp_path / "head")
    transfer.HEAD.write_bytes(b"fixture")
    (tmp_path / "protocol.json").write_text(json.dumps({"splits": {}}))
    (tmp_path / "frozen-policy.json").write_text(
        json.dumps(
            {
                "head_sha256": digest(transfer.HEAD),
                "protocol_sha256": digest(tmp_path / "protocol.json"),
            }
        )
    )
    (tmp_path / "evaluation-opened.json").write_text("already opened")
    with pytest.raises(FileExistsError):
        transfer.evaluate()


def test_app_stays_advisory_only_when_vision_model_unavailable(monkeypatch):
    import ml.inference

    def unavailable(*args, **kwargs):
        pytest.fail("Research image classifier must never be loaded by farmer API")

    monkeypatch.setattr(ml.inference, "Classifier", unavailable)
    output = io.BytesIO()
    Image.new("RGB", (256, 256), "green").save(output, format="PNG")
    with TestClient(create_app(Settings())) as client:
        for crop in ["tomato", "aman", "potato"]:
            r = client.post(
                "/api/v1/analyze",
                data={"crop": crop, "district_id": "dhaka"},
                files={"image": ("fixture.png", output.getvalue(), "image/png")},
            )
            assert r.status_code == 200
            body = r.json()
            assert body["finding"] is None and body["image"]["analyzed_by_model"] is False
            assert body["status"] == "unknown" and body["advice"]
