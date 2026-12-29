"""Unit tests for bilingual NLU bridge, dialogue acts, and eval_v3 routing."""

from __future__ import annotations

import unittest

from src.bilingual_nlu import (
    classify_dialogue_act,
    english_help_message,
    english_progress_kind,
    extract_bilingual_topic,
    normalize_bilingual_query,
    usage_hints,
)
from tools.eval_bilingual_nlu import evaluate_eval_v3
from tools.eval_dialogue_acts import evaluate_dialogue_acts
from tools.validate_bilingual import ROOT, verify_evaluation_lock


class TestBilingualNLU(unittest.TestCase):
    """Verify EN/VI/Code-mixed NLU normalization, intents, and zero lock drift."""

    def test_should_keep_evaluation_lock_intact(self) -> None:
        self.assertEqual(verify_evaluation_lock(ROOT), [])

    def test_should_preserve_samsung_ac_error_code_while_bridging_air_conditioner(self) -> None:
        samsung_code = normalize_bilingual_query("Samsung washer shows AC")
        self.assertIn("AC", samsung_code)
        self.assertIn("máy giặt", samsung_code)
        self.assertNotIn("điều hòa", samsung_code)

        daikin_ac = normalize_bilingual_query("Daikin AC blowing warm air")
        self.assertIn("điều hòa", daikin_ac)

    def test_should_map_out_of_scope_english_appliances_for_rejection(self) -> None:
        bridged = normalize_bilingual_query("My Whirlpool refrigerator is not cooling")
        self.assertIn("tủ lạnh", bridged)

    def test_should_extract_canonical_vietnamese_topics_from_english_symptoms(self) -> None:
        self.assertEqual(
            extract_bilingual_topic("Samsung washer produces way too much foam"),
            "quá nhiều bọt khi giặt",
        )
        self.assertEqual(
            extract_bilingual_topic("Daikin AC is blowing weak cool air"),
            "hiệu quả làm lạnh kém phòng không mát",
        )
        self.assertEqual(
            extract_bilingual_topic("LG washer vibrates violently during spin"),
            "máy rung và phát tiếng ồn",
        )

    def test_should_map_english_and_vinglish_usage_hints_for_washer_and_ac(self) -> None:
        self.assertIn(
            "Mở khóa trẻ em",
            usage_hints("How do I disable Child Lock on LG FV1410S4P?", "washing_machine"),
        )
        self.assertIn(
            "Vệ sinh lồng giặt",
            usage_hints("How can I run Tub Clean on Electrolux?", "washing_machine"),
        )
        self.assertIn(
            "Chỉ vắt",
            usage_hints("Làm sao bật chế độ Spin Only?", "washing_machine"),
        )
        self.assertIn(
            "Máy có chế độ sưởi không",
            usage_hints("Does Daikin FTKB25ZVMV have a HEAT mode?", "air_conditioner"),
        )

    def test_should_detect_english_multi_turn_progress_and_help_messages(self) -> None:
        self.assertEqual(
            english_progress_kind("which manual and page number did you get this from"),
            "source",
        )
        self.assertEqual(
            english_progress_kind("can you repeat the previous step again"),
            "repeat",
        )
        self.assertEqual(
            english_progress_kind("it works now the error is gone"),
            "solved",
        )
        self.assertEqual(
            classify_dialogue_act("Hello, what can you help me with?"),
            "greeting",
        )
        self.assertIn("Samsung, LG, and Electrolux", english_help_message("Which brands do you support?"))

    def test_should_pass_dialogue_act_benchmark_at_100_percent(self) -> None:
        report = evaluate_dialogue_acts(ROOT / "datasets" / "dialogue_acts.jsonl")
        self.assertGreaterEqual(report["total"], 37)
        self.assertEqual(report["accuracy"], 1.0)
        self.assertEqual(report["mismatches"], [])

    def test_should_pass_eval_v3_bilingual_nlu_benchmark_at_100_percent(self) -> None:
        report = evaluate_eval_v3(
            ROOT / "datasets" / "eval_v3" / "bilingual_eval_seed.jsonl", ROOT
        )
        self.assertEqual(report["total"], 24)
        self.assertEqual(report["accuracy"], 1.0)
        self.assertEqual(report["mismatches"], [])


if __name__ == "__main__":
    unittest.main()
