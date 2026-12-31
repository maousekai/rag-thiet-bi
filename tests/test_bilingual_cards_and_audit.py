"""Unit tests for Phase 4: EN PDF page audit helpers and canonical bilingual cards."""

from __future__ import annotations

import json
import tempfile
import unittest
from dataclasses import dataclass, field
from pathlib import Path

from src.bilingual_cards import (
    load_canonical_cards,
    localize_reply,
    lookup_canonical_card,
)
from tools.audit_en_manuals import (
    detect_en_error_pages,
    detect_en_page_range,
    score_page_language,
)
from tools.validate_bilingual import (
    ROOT,
    load_catalog_books,
    validate_canonical_cards,
    verify_evaluation_lock,
)


@dataclass
class DummyReply:
    """Minimal Reply-compatible fixture to test localization without external deps."""

    status: str
    text: str
    code: str = ""
    page: int = 0
    danger: int = 0
    book: str = ""
    model: str = ""
    fix_level: str = ""
    cards: list = field(default_factory=list)
    steps: tuple = ()
    completed: int = 0


class TestEnPdfAuditAndBilingualCards(unittest.TestCase):
    """Verify EN PDF audit detection, ADR-0001 card validation, and EN rendering."""

    def test_should_keep_evaluation_lock_intact(self) -> None:
        self.assertEqual(verify_evaluation_lock(ROOT), [])

    def test_should_detect_en_first_and_vi_first_bilingual_pdf_sections(self) -> None:
        en_page = (
            "Safety Information and Operation Guide. Check water supply tap, door lock, "
            "and power control button before running the washing machine."
        )
        en_err_page = (
            "Troubleshooting and Error Codes. Code 4C: Water is not supplied. "
            "Code 5C: Water is not draining. Code DC: Door open. Code UB: Unbalanced load."
        )
        vi_page = (
            "Hướng dẫn sử dụng máy giặt và an toàn điện. Kiểm tra vòi cấp nước, "
            "nắp cửa và nút nguồn trước khi vận hành thiết bị trong gia đình."
        )

        # EN-first layout (Daikin / Electrolux / Samsung) with an illustration gap
        en_first = [en_page, en_page, "", en_err_page, vi_page, vi_page]
        self.assertEqual(score_page_language(en_page), "en")
        self.assertEqual(score_page_language(vi_page), "vi")
        en_range = detect_en_page_range(en_first)
        self.assertEqual(en_range, (1, 4))
        self.assertEqual(
            detect_en_error_pages(en_first, en_range, {"4C", "5C", "DC", "UB"}), [4]
        )

        # VI-first layout (Panasonic)
        vi_first = [vi_page, vi_page, en_page, en_page, en_err_page]
        vi_en_range = detect_en_page_range(vi_first)
        self.assertEqual(vi_en_range, (3, 5))
        self.assertEqual(
            detect_en_error_pages(vi_first, vi_en_range, {"4C", "5C", "DC"}), [5]
        )

    def test_should_load_24_verified_canonical_bilingual_cards(self) -> None:
        cards = load_canonical_cards()
        self.assertEqual(len(cards), 24)
        self.assertIsNotNone(lookup_canonical_card("samsung", "code", code="4C"))
        self.assertIsNotNone(lookup_canonical_card("lg", "code", code="LE"))
        self.assertIsNotNone(
            lookup_canonical_card("fv1410s4p", "guide", topic="Mở khóa trẻ em")
        )

    def test_should_render_english_safe_and_dangerous_cards_per_adr_0001(self) -> None:
        safe_reply = DummyReply(
            status="answer",
            text="VI text",
            code="4C",
            page=47,
            danger=0,
            book="samsung",
            model="WA14CG5886",
            fix_level="tu_sua",
            cards=[{"book": "samsung", "kind": "code", "code": "4C", "meaning": "Không có nước cấp vào"}],
            steps=("s1", "s2"),
            completed=1,
        )
        en_safe = localize_reply(safe_reply, "My Samsung WA14CG5886 washer displays 4C")
        self.assertIn("4C · Water is not supplied", en_safe.text)
        self.assertIn("1. Check and fully open the water supply tap.", en_safe.text)

        danger_reply = DummyReply(
            status="answer",
            text="VI text",
            code="LE",
            page=32,
            danger=1,
            book="lg",
            model="T2512VBTB",
            fix_level="goi_tho",
            cards=[{"book": "lg", "kind": "code", "code": "LE", "meaning": "Động cơ bị khóa"}],
        )
        en_danger = localize_reply(danger_reply, "LG T2512VBTB washer shows LE error")
        self.assertIn("LE · Motor locked error", en_danger.text)
        self.assertIn("Avoid touching the appliance", en_danger.text)
        self.assertNotIn("1.", en_danger.text)

    def test_should_render_english_guide_and_status_while_preserving_vietnamese(self) -> None:
        guide_reply = DummyReply(
            status="guide",
            text="VI guide",
            page=31,
            book="fv1410s4p",
            model="FV1410S4P",
            cards=[{"book": "fv1410s4p", "kind": "guide", "topic": "Mở khóa trẻ em"}],
        )
        en_guide = localize_reply(guide_reply, "How do I disable Child Lock on LG FV1410S4P?")
        self.assertIn("Disable Child Lock · LG FV1410S4P", en_guide.text)
        self.assertIn("Delay End and Add Item", en_guide.text)

        # Vietnamese query must remain 100% untouched
        vi_guide = localize_reply(guide_reply, "Mở khóa trẻ em trên LG FV1410S4P thế nào?")
        self.assertEqual(vi_guide.text, "VI guide")

        ask_brand = DummyReply(status="ask_brand", text="Hãng nào?", code="4C")
        en_ask = localize_reply(ask_brand, "My washing machine is flashing 4C")
        self.assertIn("Which brand and appliance type is showing 4C", en_ask.text)

    def test_should_reject_adr_0001_violation_in_canonical_cards(self) -> None:
        catalog_books = load_catalog_books(ROOT)
        with tempfile.TemporaryDirectory() as tmp:
            bad_path = Path(tmp) / "bad_cards.jsonl"
            bad_card = {
                "id": "lg-code-le-bad",
                "kind": "code",
                "brand": "LG",
                "device_type": "washing_machine",
                "form_factor": "top_load",
                "models": ["T2511VBTB"],
                "code": "LE",
                "aliases": [],
                "safety": {
                    "danger": True,
                    "water_risk": False,
                    "is_info": False,
                    "fix_level": "self_fix",
                },
                "sources": {
                    "vi": {
                        "book": "lg",
                        "page": 32,
                        "other_pages": [],
                        "verified": True,
                        "sha256": catalog_books["lg"]["sha256"],
                    }
                },
                "i18n": {
                    "vi": {"meaning": "Động cơ bị khóa", "actions": ["Chạy lại máy."]},
                    "en": {"meaning": "Motor locked", "actions": ["Restart machine."]},
                },
            }
            bad_path.write_text(json.dumps(bad_card, ensure_ascii=False) + "\n", encoding="utf-8")
            errors = validate_canonical_cards(bad_path, catalog_books)
            self.assertTrue(any("ADR-0001 violation" in err for err in errors))


def test_ten_hang_va_ma_may_khong_tu_chuyen_sang_tieng_anh():
    from src.answer import Assistant
    from src.chat import Chat

    bot = Chat(Assistant())
    vi = bot.turn({"text": "samsung 4c"})
    en = bot.turn({"text": "My Samsung washer displays 4C"})
    assert "vòi" in vi["text"] and "Water is not supplied" in en["text"]
    assert vi["refs"] == en["refs"]
    assert bot.turn({"text": "EWF1124D3EC"})["product"] == "EWF1124D3EC"


if __name__ == "__main__":
    unittest.main()
