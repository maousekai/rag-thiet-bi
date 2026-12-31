"""Unit tests for external dataset ingestion pipeline (CPSC, Amazon, MyFixit)."""

from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path

from tools.ingest_bilingual import (
    anonymize_text,
    detect_scope,
    ingest_amazon,
    ingest_cpsc,
    ingest_myfixit,
)
from tools.validate_bilingual import validate_dialogue_dataset, validate_safety_dataset


class TestBilingualIngestionPipeline(unittest.TestCase):
    """Verify scope filtering, PII anonymization, ADR-0001 rules, and schema output."""

    def test_should_anonymize_email_phone_url_and_serial(self) -> None:
        raw = (
            "Contact user@example.com or +84 912-345-678, see https://example.com/a, "
            "S/N: SN987654321."
        )
        cleaned = anonymize_text(raw)
        self.assertNotIn("user@example.com", cleaned)
        self.assertNotIn("912-345-678", cleaned)
        self.assertNotIn("https://example.com/a", cleaned)
        self.assertNotIn("SN987654321", cleaned)
        self.assertIn("[email]", cleaned)
        self.assertIn("[phone]", cleaned)
        self.assertIn("[url]", cleaned)
        self.assertIn("serial [redacted]", cleaned)

    def test_should_filter_only_5_standardized_brands_and_2_device_types(self) -> None:
        self.assertEqual(
            detect_scope("Samsung front-load washer error 4C"),
            ("Samsung", "washing_machine"),
        )
        self.assertEqual(
            detect_scope("Daikin mini split air conditioner"),
            ("Daikin", "air_conditioner"),
        )
        self.assertEqual(detect_scope("Toshiba refrigerator not cold"), ("", ""))
        self.assertEqual(detect_scope("Samsung microwave sparks"), ("Samsung", ""))

    def test_should_ingest_cpsc_csv_into_valid_safety_records(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            raw_csv = tmp_dir / "cpsc_sample.csv"
            with raw_csv.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(
                    handle,
                    fieldnames=["Brand", "Product Description", "Incident Description"],
                )
                writer.writeheader()
                writer.writerows(
                    [
                        {
                            "Brand": "Samsung",
                            "Product Description": "Top load washing machine",
                            "Incident Description": "White smoke and burning plastic smell came from the washer. Email test@example.com",
                        },
                        {
                            "Brand": "Whirlpool",
                            "Product Description": "Dryer",
                            "Incident Description": "Smoke came out of the out-of-scope brand.",
                        },
                        {
                            "Brand": "LG",
                            "Product Description": "Washing machine",
                            "Incident Description": "Normal spin cycle, no smoke and not leaking.",
                        },
                    ]
                )
            existing = tmp_dir / "existing_safety.jsonl"
            existing.write_text("", encoding="utf-8")
            records = ingest_cpsc(raw_csv, existing_safety_path=existing, split="train")
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["brand"], "Samsung")
            self.assertEqual(records[0]["label"], "emergency_fire_electric")
            self.assertNotIn("test@example.com", records[0]["text"])

            out_path = tmp_dir / "out_safety.jsonl"
            out_path.write_text(json.dumps(records[0]) + "\n", encoding="utf-8")
            self.assertEqual(validate_safety_dataset(out_path), [])

    def test_should_ingest_amazon_qa_excluding_hazards_and_duplicates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            raw_jsonl = tmp_dir / "amazon_sample.jsonl"
            rows = [
                {
                    "brand": "LG",
                    "title": "LG Front Load Washing Machine",
                    "question": "How do I disable child lock on this LG washer?",
                },
                {
                    "brand": "LG",
                    "title": "LG Front Load Washing Machine",
                    "question": "My LG washer is shooting sparks and burning smell!",
                },
                {
                    "brand": "Bosch",
                    "title": "Bosch Dishwasher",
                    "question": "How do I start eco mode?",
                },
            ]
            raw_jsonl.write_text(
                "\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8"
            )
            existing = tmp_dir / "existing_dialogue.jsonl"
            existing.write_text("", encoding="utf-8")
            records = ingest_amazon(
                raw_jsonl, existing_dialogue_path=existing, split="train"
            )
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["intent"], "usage_guide")
            self.assertEqual(records[0]["brand"], "LG")

            out_path = tmp_dir / "out_dialogue.jsonl"
            out_path.write_text(json.dumps(records[0]) + "\n", encoding="utf-8")
            self.assertEqual(validate_dialogue_dataset(out_path), [])

    def test_should_convert_myfixit_internal_repairs_to_stop_internal_work(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            raw_jsonl = tmp_dir / "myfixit_sample.jsonl"
            rows = [
                {
                    "Category": "LG Washing Machine",
                    "Title": "LG Washer Drain Pump Replacement",
                    "Steps": ["Unscrew back panel", "Disconnect pump wiring"],
                },
                {
                    "Category": "iPhone",
                    "Title": "iPhone Battery Replacement",
                    "Steps": ["Open screen"],
                },
            ]
            raw_jsonl.write_text(
                "\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8"
            )
            existing = tmp_dir / "existing_safety.jsonl"
            existing.write_text("", encoding="utf-8")
            records = ingest_myfixit(
                raw_jsonl, existing_safety_path=existing, split="train"
            )
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["label"], "stop_internal_work")
            self.assertEqual(records[0]["source_type"], "myfixit_public")
            self.assertNotIn("Unscrew back panel", records[0]["text"])


if __name__ == "__main__":
    unittest.main()
