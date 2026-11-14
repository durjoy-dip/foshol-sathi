"""Research acceptance policy. Calibration alone never authorizes release."""

import hashlib
import json

from ml.common import CANDIDATES, LOCK, canonical


def policy_id(policy):
    clean = {k: v for k, v in policy.items() if k != "id"}
    return hashlib.sha256(json.dumps(clean, sort_keys=True).encode()).hexdigest()


def decide(scores, labels, model, policy=None):
    ordered = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
    top = ordered[0]
    label = labels[top]
    candidate = canonical(label)
    if model == "resnet" and not label.startswith("Tomato___"):
        return "unknown", "crop_mismatch"
    if candidate not in CANDIDATES:
        return "unknown", "unsupported_condition"
    if policy is None:
        return "unknown", "policy_not_validated"
    if (
        policy.get("model") != model
        or policy.get("revision") != LOCK["models"][model]["revision"]
        or policy.get("labels") != labels
        or policy.get("id") != policy_id(policy)
    ):
        raise ValueError("Policy does not match model, labels, revision or fingerprint")
    # This harness only produces research policies. No app may treat these as release approval.
    rule = policy.get("rules", {}).get(candidate)
    if rule and scores[top] >= rule["score"] and scores[top] - scores[ordered[1]] >= rule["margin"]:
        return candidate, "research_policy_acceptance"
    return "unknown", "uncertain"


def calibrate(records, labels, model, calibration_fingerprint):
    rules = {}
    for candidate in CANDIDATES:
        best = None
        positives = sum(r["truth"] == candidate for r in records)
        if positives < 20 or len(records) - positives < 20:
            continue
        for threshold in [i / 100 for i in range(0, 101, 5)]:
            for margin in [0, 0.1, 0.2, 0.3, 0.4, 0.5]:
                accepted = []
                for r in records:
                    order = sorted(range(len(labels)), key=lambda i: r["scores"][i], reverse=True)
                    if canonical(labels[order[0]]) != candidate:
                        continue
                    if r["scores"][order[0]] >= threshold and (
                        r["scores"][order[0]] - r["scores"][order[1]] >= margin
                    ):
                        accepted.append(r)
                correct = sum(r["truth"] == candidate for r in accepted)
                # Prototype targets; all negatives count against precision. Abstain if too few data.
                if len(accepted) < 20 or not positives:
                    continue
                if correct / len(accepted) < 0.9 or correct / positives < 0.5:
                    continue
                rank = (correct, -len(accepted) + correct, threshold, margin)
                if best is None or rank > best[0]:
                    best = (
                        rank,
                        {
                            "score": threshold,
                            "margin": margin,
                            "accepted": len(accepted),
                            "correct": correct,
                        },
                    )
        if best:
            rules[candidate] = best[1]
    policy = {
        "model": model,
        "revision": LOCK["models"][model]["revision"],
        "labels": labels,
        "calibration_fingerprint": calibration_fingerprint,
        "rules": rules,
        "release_approved": False,
        "status": "research_only_requires_independent_evaluation",
    }
    policy["id"] = policy_id(policy)
    return policy
