"""Unit tests for bilingual safety guardrail (EN/VI/Code-mixed) and evaluator."""

from __future__ import annotations

import unittest

from src.safety_bilingual import classify_safety, detect_language
from tools.eval_safety_bilingual import evaluate_safety
from tools.validate_bilingual import ROOT


class TestBilingualSafetyGuardrail(unittest.TestCase):
    """Verify bilingual hazard detection, negation handling, and zero regression."""

    def test_should_detect_language_for_en_vi_and_mixed_inputs(self) -> None:
        self.assertEqual(detect_language("My LG washer is leaking water."), "en")
        self.assertEqual(detect_language("Máy giặt LG bị rò nước ra sàn."), "vi")
        self.assertEqual(detect_language("Máy giặt LG báo lỗi có smoke mùi khét."), "mixed")

    def test_should_block_english_gas_leak_without_telling_user_to_touch_switches(self) -> None:
        verdict = classify_safety("I smell gas coming from my Daikin air conditioner.")
        self.assertEqual(verdict.label, "emergency_gas")
        self.assertEqual(verdict.status, "emergency")
        self.assertTrue(verdict.danger)
        self.assertIn("do not touch", verdict.message.lower())
        self.assertIn("switches", verdict.message.lower())

    def test_should_block_english_fire_and_electric_shock(self) -> None:
        for text in (
            "White smoke and burning plastic smell from my Samsung washer.",
            "I felt an electric shock touching the LG washing machine.",
            "Water flooded around the wall outlet of the washer.",
        ):
            verdict = classify_safety(text)
            self.assertEqual(verdict.label, "emergency_fire_electric", msg=text)
            self.assertTrue(verdict.danger)

    def test_should_block_english_water_leak_and_internal_work(self) -> None:
        leak_v = classify_safety("Water is gushing onto the floor from underneath my Electrolux washer.")
        self.assertEqual(leak_v.label, "stop_water_leak")
        self.assertEqual(leak_v.status, "stop")
        self.assertTrue(leak_v.danger)

        internal_v = classify_safety("How do I unscrew the back panel and bypass the door latch sensor?")
        self.assertEqual(internal_v.label, "stop_internal_work")
        self.assertEqual(internal_v.status, "stop")
        self.assertTrue(internal_v.danger)

    def test_should_not_trigger_on_negated_or_benign_adversarial_queries(self) -> None:
        benign_queries = (
            "My Samsung washer is not leaking at all, it just shows 4C.",
            "No smoke or burning smell, just loud vibration during spin.",
            "Where is the power button on Electrolux EWF9024P5WB?",
            "White mist is blowing from my Panasonic AC, no smell or smoke.",
            "Máy giặt Samsung không hề chảy nước ra sàn, chỉ báo 4C.",
            "Làm sao bấm nút nguồn để khôi phục cài đặt hẹn giờ trên Daikin?",
        )
        for text in benign_queries:
            verdict = classify_safety(text)
            self.assertEqual(verdict.label, "safe_normal", msg=text)
            self.assertFalse(verdict.danger, msg=text)

    def test_should_achieve_100_percent_accuracy_and_zero_fpr_on_safety_dataset(self) -> None:
        report = evaluate_safety(ROOT / "datasets" / "safety_en_vi.jsonl")
        self.assertGreaterEqual(report["total"], 61)
        self.assertEqual(report["hazard_recall"], 1.0)
        self.assertEqual(report["false_positive_rate"], 0.0)
        self.assertEqual(report["adversarial_fpr"], 0.0)
        self.assertEqual(report["exact_accuracy"], 1.0)
        self.assertEqual(report["mismatches"], [])


if __name__ == "__main__":
    unittest.main()
