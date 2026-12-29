"""Evaluate src.bilingual_nlu.classify_dialogue_act against datasets/dialogue_acts.jsonl."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from typing import Any

from src.bilingual_nlu import classify_dialogue_act
from tools.validate_bilingual import ROOT, load_jsonl


def evaluate_dialogue_acts(
    dataset_path: Path,
    *,
    splits: set[str] | None = None,
) -> dict[str, Any]:
    """Measure exact dialogue-act accuracy overall and per intent."""
    records, parse_errors = load_jsonl(dataset_path)
    if parse_errors:
        raise ValueError("; ".join(parse_errors))
    if splits:
        records = [r for r in records if r["split"] in splits]

    total = len(records)
    hits = 0
    per_intent: Counter[str] = Counter()
    per_intent_hit: Counter[str] = Counter()
    mismatches: list[dict[str, str]] = []

    for row in records:
        gold = row["intent"]
        pred = classify_dialogue_act(row["text"])
        per_intent[gold] += 1
        if pred == gold:
            hits += 1
            per_intent_hit[gold] += 1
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

    return {
        "total": total,
        "accuracy": hits / max(1, total),
        "per_intent": {
            intent: f"{per_intent_hit[intent]}/{count}"
            for intent, count in sorted(per_intent.items())
        },
        "mismatches": mismatches,
    }


def main() -> int:
    """CLI entrypoint for bilingual dialogue-act evaluation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--split", choices=["all", "train", "dev", "eval_v3"], default="all"
    )
    args = parser.parse_args()
    selected = None if args.split == "all" else {args.split}
    report = evaluate_dialogue_acts(
        ROOT / "datasets" / "dialogue_acts.jsonl", splits=selected
    )
    print(
        f"Dialogue Act Eval ({args.split}): total={report['total']} "
        f"accuracy={report['accuracy']:.1%}"
    )
    print("Per intent:", report["per_intent"])
    if report["mismatches"]:
        print("Mismatches:")
        for item in report["mismatches"]:
            print(" -", item)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
