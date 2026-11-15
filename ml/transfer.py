"""Bounded, offline Phase 8.6 research. Never imported by the farmer API.

Freeze the existing ResNet encoder, fit two tiny linear heads, select on validation,
calibrate on separate A images, then open a new A test and the previously seen B
smoke screen once. The original 563-image reserved set is never decoded/inferred.
"""

import argparse
import collections
import json
import os
import random
import resource
import time
from pathlib import Path

import imagehash
import numpy as np

from ml.common import LOCK, decode, digest, image_path, write_json
from ml.metrics import proportion

A = "jttrv2w27r"
B = "74zvtzx9pr"
LABELS = [
    "Bacteiral Spot",
    "Early Blight",
    "Healthy",
    "Late Blight",
    "Leaf Miner Flies",
    "Magnesium Deficiency",
    "Yellow Leaf Curl Virus",
]
B_ALIASES = {"Bacterial_Spot": "Bacteiral Spot", "Disease_Free": "Healthy"}
ORIGINAL_ALIASES = {
    "Tomato___Bacterial_spot": "Bacteiral Spot",
    "Tomato___Early_blight": "Early Blight",
    "Tomato___healthy": "Healthy",
    "Tomato___Late_blight": "Late Blight",
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus": "Yellow Leaf Curl Virus",
}
SEED = 20261115
PRIVATE = Path("data/private/phase86")
PUBLIC = Path("reports/phase86")
MANIFESTS = Path("data/manifests/phase86")
HEAD = Path("models/checkpoints/phase86/head.safetensors")


def load_rows(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def make_splits(inventory, old):
    used = {r["sha256"] for rows in old.values() for r in rows}
    pool = [
        r
        for r in inventory["rows"]
        if r["source_id"] == A
        and not r["decode_error"]
        and r["group_size"] == 1
        and r["sha256"] not in used
    ]
    parts = {
        k: [] for k in ["train", "validation", "calibration", "source_test", "external_screen"]
    }
    rng = random.Random(SEED)
    for label in LABELS:
        rows = sorted([r for r in pool if r["source_label"] == label], key=lambda r: r["sha256"])
        rng.shuffle(rows)
        if len(rows) < 30:
            raise ValueError("insufficient singleton class support")
        n = int(len(rows) * 0.15)
        parts["validation"].extend(rows[:n])
        parts["source_test"].extend(rows[n : 2 * n])
        parts["train"].extend(rows[2 * n :])
    by_hash = {r["sha256"]: r for r in inventory["rows"]}
    parts["calibration"] = [by_hash[r["sha256"]] for r in old["calibration"]]
    parts["external_screen"] = [by_hash[r["sha256"]] for r in old["smoke"]]
    seen = set()
    reserved = {r["sha256"] for r in old["final"]}
    for name, rows in parts.items():
        for i, row in enumerate(rows):
            if row["sha256"] in seen or row["sha256"] in reserved or row["group_size"] != 1:
                raise ValueError("split overlap/reserved/duplicate group")
            seen.add(row["sha256"])
            label = (
                row["source_label"] if row["source_id"] == A else B_ALIASES.get(row["source_label"])
            )
            rows[i] = {
                k: row[k]
                for k in [
                    "source_id",
                    "source_version",
                    "source_label",
                    "relative_path",
                    "sha256",
                    "phash",
                    "group_id",
                    "bytes",
                ]
            } | {
                "partition": name,
                "research_label": label,
                "licence_url": "https://creativecommons.org/licenses/by/4.0/",
            }
    return parts


def audit_metadata(parts, reserved, inventory):
    """Check every selected group/hash and all known cross-partition pHash pairs."""
    positions = {}
    hashes = {}
    groups = {}
    for name, rows in {**parts, "reserved_metadata_only": reserved}.items():
        for row in rows:
            key = row["relative_path"]
            if key in positions or row["sha256"] in hashes or row["group_id"] in groups:
                raise ValueError("overlapping paths, hashes or groups")
            positions[key] = name
            hashes[row["sha256"]] = name
            groups[row["group_id"]] = name
    conflicts = [
        p
        for p in inventory["pairs"]
        if p["a"] in positions and p["b"] in positions and positions[p["a"]] != positions[p["b"]]
    ]
    if conflicts:
        raise ValueError("known perceptual/capture leakage")
    return {
        "passed": True,
        "known_cross_split_hash_group_phash_matches": 0,
        "reserved_images_opened": False,
        "capture_independence": "unknown; inferred groups only",
    }


def prepare():
    if MANIFESTS.exists() or PUBLIC.exists():
        raise ValueError("refusing to overwrite Phase 8.6 experiment")
    inventory_path = Path("data/private/phase3/inventory.json")
    inventory = json.loads(inventory_path.read_text())
    old = {
        s: load_rows(f"data/manifests/phase3/{s}.jsonl") for s in ["calibration", "smoke", "final"]
    }
    parts = make_splits(inventory, old)
    audit = audit_metadata(parts, old["final"], inventory)
    # Inspect actual paths/sizes for both sources without opening reserved pixels.
    for row in inventory["rows"]:
        if image_path("data/raw", row["relative_path"]).stat().st_size != row["bytes"]:
            raise ValueError("inventory file missing or size changed")
    MANIFESTS.mkdir(parents=True)
    for name, rows in parts.items():
        (MANIFESTS / (name + ".jsonl")).write_text("".join(json.dumps(r) + "\n" for r in rows))
    protocol = {
        "seed": SEED,
        "status": "FROZEN_BEFORE_TRAINING",
        "labels": LABELS,
        "target": "Source-folder appearance classification only; no validated visual-symptom labels",
        "encoder": LOCK["models"]["resnet"],
        "encoder_frozen": True,
        "head": "512x7 linear softmax; standardization fitted on train only",
        "candidates": [{"weight_decay": v, "steps": 200, "lr": 0.02} for v in [0.0001, 0.01]],
        "selection": "validation macro F1, then lower validation cross entropy",
        "acceptance": "train class cosine-distance p95 plus calibration-only score/margin rules; raw softmax is uncalibrated",
        "time_limit_seconds": 480,
        "torch_threads": 2,
        "batch_size": 16,
        "splits": {
            name: {
                "count": len(rows),
                "classes": dict(collections.Counter(r["source_label"] for r in rows)),
                "manifest_sha256": digest(MANIFESTS / (name + ".jsonl")),
            }
            for name, rows in parts.items()
        },
        "audit": audit,
        "inventory_sha256": digest(inventory_path),
        "external_mapping": B_ALIASES,
        "external_limit": "B smoke previously used for Phase 3 model selection, not a blind independent holdout; upstream pretraining overlap unknown",
        "reserved_count_untouched": len(old["final"]),
        "deployment_gate": {
            "expert_reviewed_symptom_labels": False,
            "fresh_independent_field_source": False,
            "adequate_real_ood_controls": False,
            "numerical_requirements": "per intended class accepted precision Wilson95 lower >=.90, correct accepted recall >=.50; no unsupported/control acceptance",
            "note": "All evidence prerequisites AND numerical checks required. Never deploy a head solely on same-source accuracy.",
        },
    }
    write_json(PUBLIC / "protocol.json", protocol)
    write_json(
        PUBLIC / "dataset_audit.json",
        {
            "counts": inventory["counts"],
            "decode_rejected": inventory["decode_rejected"],
            "exact_duplicate_pairs": inventory["exact_duplicate_pairs"],
            "cross_label_exact_pairs": sum(
                p["exact"]
                and next(
                    r["source_label"] for r in inventory["rows"] if r["relative_path"] == p["a"]
                )
                != next(
                    r["source_label"] for r in inventory["rows"] if r["relative_path"] == p["b"]
                )
                for p in inventory["pairs"]
            ),
            "all_duplicate_candidate_pairs": len(inventory["pairs"]),
            "cross_source_candidate_pairs": inventory["cross_source_pairs"],
            "exclusions": "All decode/size rejects, all non-singleton components; original A calibration excluded from training; B never trained",
            "label_quality": "Source folder labels; no agronomist adjudication. No symptom/disease equivalence invented.",
            "actual_file_paths_and_sizes_verified": len(inventory["rows"]),
            "leakage": audit,
        },
    )
    print(json.dumps(protocol["splits"], indent=2), flush=True)


def metrics(truth, prediction, labels=LABELS):
    truth, prediction = np.asarray(truth), np.asarray(prediction)
    matrix = np.zeros((len(labels) + 1, len(labels) + 1), dtype=int)
    for t, p in zip(truth, prediction, strict=True):
        matrix[t if t >= 0 else len(labels), p if p >= 0 else len(labels)] += 1
    per_class = {}
    for i, label in enumerate(labels):
        tp, support, predicted = int(matrix[i, i]), int(matrix[i].sum()), int(matrix[:, i].sum())
        precision, recall = tp / predicted if predicted else 0, tp / support if support else 0
        per_class[label] = {
            "support": support,
            "precision": proportion(tp, predicted),
            "recall": proportion(tp, support),
            "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0,
        }
    present = [v["f1"] for v in per_class.values() if v["support"]]
    return {
        "samples": len(truth),
        "accuracy": proportion(int((truth == prediction).sum()), len(truth)),
        "macro_f1": float(np.mean(present)) if present else None,
        "macro_denominator": len(present),
        "per_class": per_class,
        "confusion_labels": labels + ["unsupported_prediction_or_rejected"],
        "confusion_matrix": matrix.tolist(),
    }


def softmax(x):
    if not np.isfinite(x).all():
        raise ValueError("non-finite logits")
    x = x - x.max(axis=1, keepdims=True)
    e = np.exp(x)
    return e / e.sum(axis=1, keepdims=True)


def distances(x, centers):
    unit = x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)
    return 1 - unit @ centers.T


def fit_rules(y, scores, distance, radii):
    pred = scores.argmax(1)
    ordered = np.sort(scores, axis=1)
    rules = {}
    for i in range(len(LABELS)):
        if (y == i).sum() < 20:
            continue
        best = None
        for cutoff in [0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99]:
            for margin in [0, 0.1, 0.2, 0.3]:
                mask = (
                    (pred == i)
                    & (scores[:, i] >= cutoff)
                    & ((ordered[:, -1] - ordered[:, -2]) >= margin)
                    & (distance[:, i] <= radii[i])
                )
                n, correct = int(mask.sum()), int(((y == i) & mask).sum())
                if n < 20 or correct / n < 0.9 or correct / int((y == i).sum()) < 0.5:
                    continue
                rank = (correct, -(n - correct), cutoff, margin)
                if best is None or rank > best[0]:
                    best = (
                        rank,
                        {"score": cutoff, "margin": margin, "accepted": n, "correct": correct},
                    )
        if best:
            rules[str(i)] = best[1]
    return rules


def accept(scores, distance, radii, rules):
    if not all(np.isfinite(v).all() for v in [scores, distance, radii]):
        raise ValueError("non-finite acceptance input")
    pred = scores.argmax(1)
    sorted_scores = np.sort(scores, axis=1)
    result = np.full(len(pred), -1)
    for j, i in enumerate(pred):
        rule = rules.get(str(i))
        if (
            rule
            and scores[j, i] >= rule["score"]
            and sorted_scores[j, -1] - sorted_scores[j, -2] >= rule["margin"]
            and distance[j, i] <= radii[i]
        ):
            result[j] = i
    return result


def extract(rows, model, deadline):
    """Only explicitly selected originals; verify every hash and pHash again."""
    reserved = {r["sha256"] for r in load_rows("data/manifests/phase3/final.jsonl")}
    all_features, all_logits, latencies = [], [], []
    for offset in range(0, len(rows), 16):
        if time.monotonic() > deadline:
            raise TimeoutError("research timebox expired")
        batch = rows[offset : offset + 16]
        images = []
        start = time.perf_counter()
        try:
            for row in batch:
                if row["sha256"] in reserved:
                    raise ValueError("refusing reserved image inference")
                path = image_path("data/raw", row["relative_path"])
                if digest(path) != row["sha256"]:
                    raise ValueError("image hash changed")
                im = decode(path)
                images.append(im)
                if row.get("phash") and str(imagehash.phash(im)) != row["phash"]:
                    raise ValueError("image pHash changed")
            with model.torch.inference_mode():
                tensor = model.processor(images=images, return_tensors="pt")["pixel_values"]
                pooled = model.model.resnet(pixel_values=tensor.float()).pooler_output
                original_logits = model.model.classifier(pooled)
            all_features.append(pooled.flatten(1).numpy())
            all_logits.append(original_logits.numpy())
            latencies.append({"batch": len(batch), "seconds": time.perf_counter() - start})
        finally:
            for im in images:
                im.close()
        if offset % 256 == 0:
            print("features", offset + len(batch), "/", len(rows), flush=True)
    return np.concatenate(all_features), np.concatenate(all_logits), latencies


def verify_manifests(protocol):
    for name, spec in protocol["splits"].items():
        if digest(MANIFESTS / (name + ".jsonl")) != spec["manifest_sha256"]:
            raise ValueError("frozen manifest changed")


def train():
    import torch
    from safetensors.torch import save_file

    from ml.inference import Classifier

    if (PUBLIC / "training.json").exists() or HEAD.exists():
        raise ValueError("refusing to overwrite trained experiment")
    protocol = json.loads((PUBLIC / "protocol.json").read_text())
    verify_manifests(protocol)
    start = time.monotonic()
    deadline = start + protocol["time_limit_seconds"]
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    model = Classifier("resnet", "models/checkpoints")
    model.model.requires_grad_(False)
    PRIVATE.mkdir(parents=True, exist_ok=True)
    arrays, timings = {}, {}
    for name in ["train", "validation", "calibration"]:
        rows = load_rows(MANIFESTS / (name + ".jsonl"))
        x, original, timing = extract(rows, model, deadline)
        y = np.array([LABELS.index(r["research_label"]) for r in rows])
        arrays[name] = (x, y)
        timings[name] = timing
        np.savez(PRIVATE / (name + ".npz"), x=x, y=y, original_logits=original)
    tx, ty = arrays["train"]
    mean, std = tx.mean(0), np.maximum(tx.std(0), 1e-4)
    xt, yt = torch.tensor((tx - mean) / std), torch.tensor(ty)
    vx, vy = arrays["validation"]
    vxt = torch.tensor((vx - mean) / std)
    weight = torch.tensor(
        len(ty) / (len(LABELS) * np.bincount(ty, minlength=len(LABELS))), dtype=torch.float32
    )
    candidates = []
    for config in protocol["candidates"]:
        torch.manual_seed(SEED)
        head = torch.nn.Linear(tx.shape[1], len(LABELS))
        optimizer = torch.optim.AdamW(
            head.parameters(), lr=config["lr"], weight_decay=config["weight_decay"]
        )
        for _ in range(config["steps"]):
            if time.monotonic() > deadline:
                raise TimeoutError("training timebox expired")
            optimizer.zero_grad()
            loss = torch.nn.functional.cross_entropy(head(xt), yt, weight=weight)
            loss.backward()
            optimizer.step()
        head.eval()
        with torch.inference_mode():
            logits = head(vxt)
            score = metrics(vy, logits.argmax(1).numpy())
            val_loss = float(torch.nn.functional.cross_entropy(logits, torch.tensor(vy)))
        candidates.append(
            {
                "config": config,
                "metrics": score,
                "loss": val_loss,
                "state": {k: v.detach().clone() for k, v in head.state_dict().items()},
            }
        )
    chosen = max(candidates, key=lambda c: (c["metrics"]["macro_f1"], -c["loss"]))
    head.load_state_dict(chosen["state"])
    unit = tx / np.maximum(np.linalg.norm(tx, axis=1, keepdims=True), 1e-12)
    centers = np.stack([unit[ty == i].mean(0) for i in range(len(LABELS))])
    centers /= np.maximum(np.linalg.norm(centers, axis=1, keepdims=True), 1e-12)
    td = distances(tx, centers)
    radii = np.array([np.quantile(td[ty == i, i], 0.95) for i in range(len(LABELS))])
    cx, cy = arrays["calibration"]
    with torch.inference_mode():
        cs = torch.softmax(head(torch.tensor((cx - mean) / std)), 1).numpy()
    rules = fit_rules(cy, cs, distances(cx, centers), radii)
    HEAD.parent.mkdir(parents=True, exist_ok=True)
    save_file(
        {
            **chosen["state"],
            "mean": torch.tensor(mean),
            "std": torch.tensor(std),
            "centers": torch.tensor(centers),
            "radii": torch.tensor(radii),
        },
        str(HEAD),
    )
    policy = {
        "labels": LABELS,
        "head_sha256": digest(HEAD),
        "protocol_sha256": digest(PUBLIC / "protocol.json"),
        "encoder_revision": model.spec["revision"],
        "rules": rules,
        "release_approved": False,
        "note": "Frozen before all new test/external/control inference. Softmax not calibrated probability.",
    }
    write_json(PUBLIC / "frozen-policy.json", policy)
    write_json(
        PUBLIC / "training.json",
        {
            "seconds": time.monotonic() - start,
            "trainable_parameters": sum(p.numel() for p in head.parameters()),
            "encoder_trainable_parameters": sum(
                p.numel() for p in model.model.parameters() if p.requires_grad
            ),
            "candidates": [{k: v for k, v in c.items() if k != "state"} for c in candidates],
            "selected": chosen["config"],
            "feature_extraction_batches": timings,
            "calibration": metrics(cy, cs.argmax(1)),
            "policy": policy,
            "peak_process_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
        },
    )
    print(
        "trained",
        sum(p.numel() for p in head.parameters()),
        "parameters; seconds",
        time.monotonic() - start,
        flush=True,
    )


def evaluate():
    from safetensors.torch import load_file

    from ml.inference import Classifier

    protocol = json.loads((PUBLIC / "protocol.json").read_text())
    policy = json.loads((PUBLIC / "frozen-policy.json").read_text())
    verify_manifests(protocol)
    if (
        digest(HEAD) != policy["head_sha256"]
        or digest(PUBLIC / "protocol.json") != policy["protocol_sha256"]
    ):
        raise ValueError("changed model/protocol after policy freeze")
    with (PUBLIC / "evaluation-opened.json").open("x") as marker:
        json.dump(
            {
                "policy_sha256": digest(PUBLIC / "frozen-policy.json"),
                "note": "Evaluation consumed even on failure; no post-test tuning/retest",
            },
            marker,
        )
    model = Classifier("resnet", "models/checkpoints")
    state = {k: v.numpy() for k, v in load_file(str(HEAD)).items()}
    if model.spec["revision"] != policy["encoder_revision"]:
        raise ValueError("encoder changed after policy freeze")
    report = {"status": "MEASURED_RESEARCH_ONLY", "release_approved": False, "partitions": {}}
    all_records = {}
    deadline = time.monotonic() + protocol["time_limit_seconds"]
    for name in ["source_test", "external_screen", "controls"]:
        if name == "controls":
            receipts = (
                json.loads(Path("data/private/phase86-controls.json").read_text())
                if Path("data/private/phase86-controls.json").exists()
                else []
            )
            rows = [
                r
                | {
                    "research_label": None,
                    "source_label": r["name"],
                    "source_id": r.get("source_id", "commons-nonleaf"),
                }
                for r in receipts
                if r["status"] == "acquired"
            ]
        else:
            rows = load_rows(MANIFESTS / (name + ".jsonl"))
        if not rows:
            report["partitions"][name] = {"status": "NOT VERIFIED; no real controls acquired"}
            continue
        x, original, timing = extract(rows, model, deadline)
        logits = ((x - state["mean"]) / state["std"]) @ state["weight"].T + state["bias"]
        scores = softmax(logits)
        distance = distances(x, state["centers"])
        raw = scores.argmax(1)
        accepted = accept(scores, distance, state["radii"], policy["rules"])
        truth = np.array(
            [LABELS.index(r["research_label"]) if r["research_label"] else -1 for r in rows]
        )
        mask = truth >= 0
        original_labels = [model.labels[i] for i in original.argmax(1)]
        baseline = np.array(
            [
                LABELS.index(ORIGINAL_ALIASES[p]) if p in ORIGINAL_ALIASES else -1
                for p in original_labels
            ]
        )
        compatible = mask & np.isin(truth, [LABELS.index(l) for l in ORIGINAL_ALIASES.values()])
        chosen = accepted >= 0
        subset = {
            "samples": len(rows),
            "supported": int(mask.sum()),
            "raw_supported": metrics(truth[mask], raw[mask]),
            "accepted_supported": metrics(truth[mask], accepted[mask]),
            "selective_all_inputs": metrics(truth, accepted),
            "centroid_supported": metrics(truth[mask], distance[mask].argmin(1)),
            "original_resnet_compatible_only": metrics(truth[compatible], baseline[compatible]),
            "coverage": proportion(int(chosen.sum()), len(rows)),
            "accepted_precision": proportion(
                int(((accepted == truth) & chosen & mask).sum()), int(chosen.sum())
            ),
            "unsupported_acceptance": proportion(int((chosen & ~mask).sum()), int((~mask).sum())),
            "nonhealthy_to_healthy": proportion(
                int(
                    (
                        (accepted == LABELS.index("Healthy")) & (truth != LABELS.index("Healthy"))
                    ).sum()
                ),
                int((truth != LABELS.index("Healthy")).sum()),
            ),
            "decode_hash_phash_preprocess_inference_batches": timing,
        }
        report["partitions"][name] = subset
        records = [
            {
                "sample_id": r["sha256"][:20],
                "source_id": r["source_id"],
                "source_label": r["source_label"],
                "truth": r["research_label"],
                "raw_label": LABELS[int(raw[i])],
                "accepted_label": LABELS[int(accepted[i])] if accepted[i] >= 0 else None,
                "score": float(scores[i, raw[i]]),
                "distance": float(distance[i, raw[i]]),
                "original_label": original_labels[i],
            }
            for i, r in enumerate(rows)
        ]
        all_records[name] = records
        print(
            name,
            "accuracy",
            subset["raw_supported"]["accuracy"]["rate"],
            "accepted",
            int(chosen.sum()),
            flush=True,
        )
    report["peak_process_rss_bytes"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    report["single_image_latency_seconds"] = []
    for row in load_rows(MANIFESTS / "source_test.jsonl")[:8]:
        start = time.perf_counter()
        x, _, _ = extract([row], model, deadline)
        softmax(((x - state["mean"]) / state["std"]) @ state["weight"].T + state["bias"])
        report["single_image_latency_seconds"].append(time.perf_counter() - start)
    report["gate"] = {
        "decision": "FAIL — RESEARCH ONLY",
        "release_approved": False,
        "reasons": [
            "No expert-reviewed visual-symptom labels or intended-use adjudication",
            "No fresh blind independent field source; B screen previously seen",
            "Three obvious non-leaf controls at most; no representative other-crop/OOD validation",
            "Unknown capture and upstream pretrained-training overlap",
        ],
        "production_image_assistance_enabled": False,
        "prerequisite_checks": {
            k: v for k, v in protocol["deployment_gate"].items() if isinstance(v, bool)
        },
        "numerical_checks": {
            label: {
                "precision_lower_95": spec["precision"]["wilson95"][0]
                if spec["precision"]["wilson95"]
                else None,
                "recall": spec["recall"]["rate"],
                "passes": bool(
                    spec["precision"]["wilson95"]
                    and spec["precision"]["wilson95"][0] >= 0.9
                    and (spec["recall"]["rate"] or 0) >= 0.5
                ),
            }
            for label, spec in report["partitions"]["external_screen"]["selective_all_inputs"][
                "per_class"
            ].items()
        },
    }
    write_json(PUBLIC / "evaluation.json", report)
    write_json(PUBLIC / "predictions.json", all_records)


def main():
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["prepare", "train", "evaluate"])
    args = parser.parse_args()
    {"prepare": prepare, "train": train, "evaluate": evaluate}[args.stage]()


if __name__ == "__main__":
    main()
