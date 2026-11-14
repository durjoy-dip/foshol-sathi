"""Metrics include abstentions and explicit denominators; no hidden success filtering."""

import math
from collections import Counter

from ml.common import CANDIDATES


def proportion(success, total):
    if not total:
        return {"numerator": success, "denominator": total, "rate": None, "wilson95": None}
    z = 1.959963984540054
    p = success / total
    denominator = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denominator
    delta = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator
    return {
        "numerator": success,
        "denominator": total,
        "rate": p,
        "wilson95": [max(0, center - delta), min(1, center + delta)],
    }


def summarize(records):
    if not records:
        raise ValueError("No measurements; benchmark NOT RUN")
    matrix = Counter((r["truth"], r["prediction"]) for r in records)
    raw = Counter((r["truth"], r["raw_prediction"]) for r in records)
    classes = sorted({r["truth"] for r in records} | set(CANDIDATES))
    per_class = {}
    for label in classes:
        support = sum(r["truth"] == label for r in records)
        raw_tp = raw[label, label]
        raw_precision = sum(r["raw_prediction"] == label for r in records)
        accepted = sum(r["prediction"] == label for r in records) if label != "unknown" else 0
        tp = matrix[label, label] if label != "unknown" else 0
        precision = raw_tp / raw_precision if raw_precision else 0
        recall = raw_tp / support if support else 0
        per_class[label] = {
            "support": support,
            "raw_precision": proportion(raw_tp, raw_precision),
            "raw_recall": proportion(raw_tp, support),
            "raw_f1": 2 * precision * recall / (precision + recall) if precision + recall else 0,
            "accepted_precision": proportion(tp, accepted),
            "correct_accepted_recall": proportion(tp, support),
            "abstention": proportion(
                sum(r["truth"] == label and r["prediction"] == "unknown" for r in records), support
            ),
        }
    accepted = [r for r in records if r["prediction"] != "unknown"]
    unhealthy = [
        r
        for r in records
        if r["truth"] in {"bacterial_spot", "early_blight", "late_blight", "unhealthy"}
    ]
    unsupported = [r for r in records if r["truth"] not in CANDIDATES]
    by_source = {}
    for source in sorted({r["source_id"] for r in records}):
        subset = [r for r in records if r["source_id"] == source]
        by_source[source] = {
            "samples": len(subset),
            "abstention": proportion(
                sum(r["prediction"] == "unknown" for r in subset), len(subset)
            ),
        }
    return {
        "samples": len(records),
        "per_class": per_class,
        "raw_confusion": [
            {"truth": t, "prediction": p, "count": n} for (t, p), n in sorted(raw.items())
        ],
        "confusion": [
            {"truth": t, "prediction": p, "count": n} for (t, p), n in sorted(matrix.items())
        ],
        "coverage": proportion(len(accepted), len(records)),
        "accepted_precision": proportion(
            sum(r["truth"] == r["prediction"] for r in accepted), len(accepted)
        ),
        "unhealthy_to_healthy": proportion(
            sum(r["prediction"] == "healthy_appearance" for r in unhealthy), len(unhealthy)
        ),
        "unsupported_false_acceptance": proportion(
            sum(r["prediction"] != "unknown" for r in unsupported), len(unsupported)
        ),
        "by_source": by_source,
        "interval_note": "Wilson intervals assume independent samples; capture-group correlation is not corrected.",
    }
