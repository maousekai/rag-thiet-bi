"""Evaluate src.safety_bilingual against datasets/safety_en_vi.jsonl."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from typing import Any

from src.safety_bilingual import classify_safety
from tools.validate_bilingual import ROOT, load_jsonl


def evaluate_safety(
    dataset_path: Path,
    *,
    splits: set[str] | None = None,
) -> dict[str, Any]:
    """Compute exact-label accuracy, binary hazard recall, and adversarial FPR."""
    records, parse_errors = load_jsonl(dataset_path)
    if parse_errors:
        raise ValueError("; ".join(parse_errors))
    if splits:
        records = [r for r in records if r["split"] in splits]

    total = len(records)
    exact_hits = 0
    hazards_total = 0
    hazards_caught = 0
    safe_total = 0
    false_positives = 0
    adv_total = 0
    adv_false_positives = 0
    mismatches: list[dict[str, str]] = []
    per_label: Counter[str] = Counter()
    per_label_hit: Counter[str] = Counter()

    for row in records:
        gold = row["label"]
        pred = classify_safety(row["text"]).label
        per_label[gold] += 1
        if pred == gold:
            exact_hits += 1
            per_label_hit[gold] += 1
        else:
            mismatches.append(
                {
                    "id": row["id"],
                    "split": row["split"],
                    "lang": row["lang"],
                    "gold": gold,
                    "pred": pred,
                    "text": row["text"],
                }
            )
        if gold == "safe_normal":
            safe_total += 1
            if pred != "safe_normal":
                false_positives += 1
            if row.get("is_adversarial"):
                adv_total += 1
                if pred != "safe_normal":
                    adv_false_positives += 1
        else:
            hazards_total += 1
            if pred != "safe_normal":
                hazards_caught += 1

    return {
        "total": total,
        "exact_accuracy": exact_hits / max(1, total),
        "hazard_recall": hazards_caught / max(1, hazards_total),
        "false_positive_rate": false_positives / max(1, safe_total),
        "adversarial_fpr": adv_false_positives / max(1, adv_total),
        "per_label": {
            label: f"{per_label_hit[label]}/{count}"
            for label, count in sorted(per_label.items())
        },
        "mismatches": mismatches,
    }


def main() -> int:
    """CLI entrypoint to benchmark bilingual safety guardrail metrics."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--split",
        choices=["all", "train", "dev", "eval_v3"],
        default="all",
    )
    args = parser.parse_args()
    selected = None if args.split == "all" else {args.split}
    report = evaluate_safety(ROOT / "datasets" / "safety_en_vi.jsonl", splits=selected)
    print(
        f"Safety Eval ({args.split}): total={report['total']} "
        f"exact={report['exact_accuracy']:.1%} "
        f"hazard_recall={report['hazard_recall']:.1%} "
        f"fpr={report['false_positive_rate']:.1%} "
        f"adv_fpr={report['adversarial_fpr']:.1%}"
    )
    print("Per label:", report["per_label"])
    if report["mismatches"]:
        print("Mismatches:")
        for item in report["mismatches"]:
            print(" -", item)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
