"""Load verified canonical bilingual cards and localize English replies safely.

Runs strictly outside evaluation.lock with zero external dependencies.
Never fabricates unverified repair steps: if an English card exists in
`datasets/canonical_cards_en.jsonl`, renders the verified English meaning,
ADR-0001 safety notices, and external-only steps; otherwise preserves the
verified Vietnamese source card with a transparent English note.
"""

from __future__ import annotations

import json
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from typing import Any

from .safety_bilingual import detect_language

ROOT = Path(__file__).resolve().parents[1]
CARDS_PATH = ROOT / "datasets" / "canonical_cards_en.jsonl"

LEVELS_EN: dict[str, str] = {
    "self_fix": "Safe to troubleshoot externally",
    "try_then_call": "Try one safe step, then contact service if unresolved",
    "call_technician": "Stop and contact authorized service",
    "tu_sua": "Safe to troubleshoot externally",
    "thu_roi_goi": "Try one safe step, then contact service if unresolved",
    "goi_tho": "Stop and contact authorized service",
}

STOP_EN = (
    "Avoid touching the appliance. Cut power only if the breaker or plug can be "
    "reached safely, then contact an authorized technician or service center."
)
WATER_EN = "Shut off the water supply tap only if it can be reached from a safe, dry position."
CALL_EN = "Stop if the issue persists and contact an authorized service center."


@lru_cache(maxsize=1)
def load_canonical_cards(path: Path = CARDS_PATH) -> tuple[dict[str, Any], ...]:
    """Load all canonical bilingual cards from datasets/canonical_cards_en.jsonl."""
    if not path.is_file():
        return ()
    rows: list[dict[str, Any]] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        if raw.strip():
            rows.append(json.loads(raw))
    return tuple(rows)


def lookup_canonical_card(
    book: str,
    kind: str,
    *,
    code: str = "",
    topic: str = "",
    meaning: str = "",
) -> dict[str, Any] | None:
    """Find a matching canonical bilingual card by book, kind, and key."""
    cards = load_canonical_cards()
    for row in cards:
        if row["kind"] != kind:
            continue
        vi_book = row.get("sources", {}).get("vi", {}).get("book", "")
        en_book = row.get("sources", {}).get("en", {}).get("book", "")
        if book not in {vi_book, en_book}:
            continue
        if kind == "code" and code and row.get("code") == code:
            return row
        if kind == "guide" and topic and row["i18n"]["vi"].get("topic") == topic:
            return row
        if kind == "symptom" and meaning and row["i18n"]["vi"].get("meaning") == meaning:
            return row
    return None


def _render_english_card_text(
    card_data: dict[str, Any],
    reply: Any,
) -> str:
    """Render an ADR-0001-compliant English reply from a verified canonical card."""
    en = card_data["i18n"]["en"]
    safety = card_data["safety"]
    if card_data["kind"] == "guide":
        ref = reply.model or card_data["models"][0]
        header = f"{en.get('topic') or en['meaning']} · {card_data['brand']} {ref}"
        lines = [header]
        if not reply.model:
            lines.append(
                f"Referencing {ref} as an example. Share the exact model on your appliance label to confirm."
            )
        lines.append(en.get("answer") or en["meaning"])
        return "\n".join(lines)

    title = (card_data["code"] + " · " if card_data.get("code") else "") + en["meaning"]
    label = "Status Notice" if safety["is_info"] else LEVELS_EN[safety["fix_level"]]
    lines = [title, label]

    if not reply.model:
        lines.append(
            f"Referencing {card_data['models'][0]}. Confirm the model on your label before taking action."
        )
    if card_data["brand"] == "Panasonic" and card_data.get("code"):
        lines.append(
            "Some diagnostic codes may not apply to every model. Verify with an authorized dealer."
        )

    if safety["danger"] or reply.danger:
        lines.append(STOP_EN)
        if safety["water_risk"]:
            lines.append(WATER_EN)
        return "\n".join(lines)

    if safety["fix_level"] == "call_technician":
        lines.append("Please contact an authorized service center.")
        return "\n".join(lines)

    en_steps = en.get("actions", [])
    shown_count = min(max(1, reply.completed or len(en_steps)), len(en_steps))
    lines.extend(f"{idx}. {step}" for idx, step in enumerate(en_steps[:shown_count], 1))
    if shown_count == len(en_steps) and not safety["is_info"]:
        lines.append(CALL_EN)
    return "\n".join(lines)


def _localize_status_reply(reply: Any) -> Any:
    """Translate structural non-card statuses into concise, safe English."""
    if reply.status == "ask_brand":
        msg = (
            f"Which brand and appliance type is showing {reply.code}? "
            if reply.code
            else "Which brand is your appliance? "
        ) + "Please select the brand or share the model from the rating label."
        return replace(reply, text=msg)
    if reply.status == "ask_model":
        prefix = (
            "Stop operating the appliance and do not retry. " if reply.danger else ""
        )
        return replace(
            reply,
            text=prefix
            + "Multiple models use this code with different procedures. Please share the exact model from the appliance label (cover the serial number/QR if sending a photo).",
        )
    if reply.status == "not_found":
        return replace(
            reply,
            text="No verified manual entry matches your request. Please check the brand, model on the label, and displayed code, or contact authorized service. Do not disassemble the appliance.",
        )
    if reply.status == "solved":
        msg = (
            "Even though the code cleared, please have a qualified technician verify safety before using the appliance."
            if reply.danger
            else "Noted. If the error returns, stop and contact an authorized service center."
        )
        return replace(reply, text=msg)
    return reply


def localize_reply(reply: Any, query_text: str) -> Any:
    """Localize a Reply into English only when the user query is English ('en').

    Vietnamese and code-mixed turns pass through untouched so existing behavior
    remains 100% unchanged.
    """
    if not query_text or detect_language(query_text) != "en":
        return reply
    if reply.status in {"emergency", "stop", "help", "pending", "expired"}:
        return reply
    if reply.status in {"ask_brand", "ask_model", "not_found", "solved"}:
        return _localize_status_reply(reply)
    if reply.status in {"answer", "guide"} and len(reply.cards) == 1:
        card = reply.cards[0]
        kind = card.get("kind", "guide" if reply.status == "guide" else "code")
        canonical = lookup_canonical_card(
            card.get("book", reply.book),
            kind,
            code=card.get("code", reply.code),
            topic=card.get("topic", ""),
            meaning=card.get("meaning", ""),
        )
        if canonical and "en" in canonical.get("i18n", {}):
            return replace(reply, text=_render_english_card_text(canonical, reply))
        notice = (
            "Verified English card pending page audit; showing verified official Vietnamese manual entry:\n"
        )
        return replace(reply, text=notice + reply.text)
    return reply
