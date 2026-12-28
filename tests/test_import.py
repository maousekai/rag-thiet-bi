"""Xác nhận bằng chứng trước khi lấy báo cáo Kaggle."""

import json
import zipfile

import pytest

from src.evaluate import evaluate
from tools.import_evidence import check_records, extract_data, read_zip
from tools.validate_results import verify


def test_khong_nhan_tep_khong_hop_le(tmp_path):
    path = tmp_path / "evidence.zip"
    for key in (
        "../readme.md",
        "work/secrets.csv",
        "dev/.env",
        "secrets.json",
        "dev/../../photo.jpg",
    ):
        with zipfile.ZipFile(path, "w") as ar:
            ar.writestr(key, b"abc")
        with pytest.raises(ValueError):
            read_zip(path)


def test_qua_trinh_do_dang_do_khong_duoc_cong_bo(tmp_path):
    path = tmp_path / "evidence.zip"
    with zipfile.ZipFile(path, "w") as ar:
        ar.writestr(
            "execution.json", json.dumps({"status": "INCOMPLETE", "split": "test"})
        )
        ar.writestr("evaluation.log", b"khong chep")
    with pytest.raises(ValueError, match="INCOMPLETE"):
        extract_data(read_zip(path), tmp_path / "test-out")
    assert not (tmp_path / "test-out").exists()


def test_kiem_ban_luu_khong_trung(tmp_path):
    evaluate("dev", "bm25", "none", tmp_path, "D")
    _, rows, images = verify(tmp_path)
    record = (tmp_path / "checkpoint.jsonl").read_bytes()
    check_records(record, rows, images)
    with pytest.raises(ValueError):
        check_records(record + record, rows, images)
    with pytest.raises(ValueError):
        check_records(record.splitlines()[0], rows, images)
    rows[0]["answer"] = "đã sửa"
    with pytest.raises(ValueError):
        check_records(record, rows, images)
