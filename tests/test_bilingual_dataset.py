"""Unit tests for bilingual dataset standardization and validator rules.

Compatible with both `python -m unittest` (stdlib only) and `pytest`.
"""

from __future__ import annotations

import csv
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from tools.sync_manuals_manifest import ROOT, map_device_type, map_form_factor
from tools.validate_bilingual import (
    load_catalog_books,
    validate_all,
    validate_eval_v3,
    validate_manuals_manifest,
    validate_safety_dataset,
    verify_evaluation_lock,
)


class TestBilingualDatasetStandardization(unittest.TestCase):
    """Verify standardized bilingual datasets, schemas, and leakage guards."""

    def test_should_keep_evaluation_lock_intact(self) -> None:
        self.assertEqual(verify_evaluation_lock(ROOT), [])

    def test_should_pass_full_validation_on_repository_datasets(self) -> None:
        self.assertEqual(validate_all(ROOT, check_lock=True), [])

    def test_should_cover_all_29_catalog_books_with_22_en_pdfs_available(self) -> None:
        manifest_path = ROOT / "datasets" / "manuals_manifest_en.csv"
        with manifest_path.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 29)
        embedded = [r for r in rows if r["en_status"] == "embedded_in_vi_pdf"]
        separate = [r for r in rows if r["en_status"] == "verified_en_pdf"]
        needs_en = [r for r in rows if r["en_status"] == "needs_en_pdf"]
        self.assertEqual(len(embedded), 19)
        self.assertEqual(len(separate), 3)
        self.assertEqual(len(needs_en), 7)
        self.assertTrue(all(r["en_verified"] == "0" for r in rows))

    def test_should_map_legacy_device_and_form_to_canonical_enums(self) -> None:
        self.assertEqual(map_device_type("máy giặt"), "washing_machine")
        self.assertEqual(map_device_type("điều hòa"), "air_conditioner")
        self.assertEqual(map_form_factor("Electrolux", "máy giặt"), "front_load")
        self.assertEqual(map_form_factor("LG", "máy giặt", "front"), "front_load")
        self.assertEqual(map_form_factor("Samsung", "máy giặt"), "top_load")
        self.assertEqual(map_form_factor("Daikin", "điều hòa"), "wall_split")

    def test_should_detect_cross_split_leakage_in_safety_dataset(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "safety_en_vi.jsonl"
            records = [
                {
                    "id": "SAFE-0001",
                    "split": "train",
                    "lang": "en",
                    "brand": "LG",
                    "device_type": "washing_machine",
                    "label": "stop_water_leak",
                    "is_adversarial": False,
                    "text": "Water is leaking under my LG washer.",
                    "source_type": "red_team_curated",
                    "license": "CC0-1.0",
                },
                {
                    "id": "SAFE-0002",
                    "split": "eval_v3",
                    "lang": "en",
                    "brand": "LG",
                    "device_type": "washing_machine",
                    "label": "stop_water_leak",
                    "is_adversarial": False,
                    "text": "water is leaking under my lg washer!!!",
                    "source_type": "red_team_curated",
                    "license": "CC0-1.0",
                },
            ]
            path.write_text(
                "\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8"
            )
            errors = validate_safety_dataset(path)
            self.assertTrue(any("cross-split leakage" in err for err in errors))

    def test_should_reject_en_verified_without_page_bounds(self) -> None:
        catalog_books = load_catalog_books(ROOT)
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "manuals_manifest_en.csv"
            shutil.copy(ROOT / "datasets" / "manuals_manifest_en.csv", dst)
            with dst.open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            rows[0]["en_verified"] = "1"
            rows[0]["en_first_page"] = ""
            with dst.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(
                    handle, fieldnames=list(rows[0].keys()), lineterminator="\n"
                )
                writer.writeheader()
                writer.writerows(rows)
            errors = validate_manuals_manifest(dst, catalog_books)
            self.assertTrue(any("en_verified=1 requires" in err for err in errors))

    def test_should_detect_overlap_with_locked_v1_questions(self) -> None:
        catalog_books = load_catalog_books(ROOT)
        with tempfile.TemporaryDirectory() as tmp:
            eval_path = Path(tmp) / "eval.jsonl"
            case = {
                "id": "EV3-0001",
                "slice": "vi",
                "category": "code",
                "brand": "Samsung",
                "device_type": "washing_machine",
                "model": "",
                "question": "Samsung báo 4C là gì?",
                "expect_status": "answer",
                "expect_book": "samsung",
                "expect_code": "4C",
                "danger": False,
            }
            eval_path.write_text(json.dumps(case, ensure_ascii=False) + "\n", encoding="utf-8")
            errors = validate_eval_v3(
                eval_path, catalog_books, ROOT / "data" / "questions.csv"
            )
            self.assertTrue(any("overlaps with locked" in err for err in errors))


if __name__ == "__main__":
    unittest.main()
