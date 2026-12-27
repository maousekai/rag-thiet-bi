from pathlib import Path

import pytest

from src.evaluate import evaluate
from src.finetune import eligible, group_split, run
from src.index import Index


def test_giai_phong_truoc_khi_nap_llm():
    i = Index.__new__(Index)
    i.encoder = object()
    i.vectors = {"hỏi": [1, 2]}
    i.release()
    assert i.encoder is None and i.vectors["hỏi"] == [1, 2]
    with pytest.raises(ValueError, match="mã hóa"):
        i.search("câu khác")


def test_khong_cham_anh_trong_dev(tmp_path):
    with pytest.raises(ValueError, match="ảnh"):
        evaluate("dev", "bm25", "none", tmp_path, "D", include_images=True)


def test_khong_tinh_chinh_sai_dieu_kien():
    def data(x):
        return {"split": "dev", "results": {"D": {"symptom_hit3": x}}}

    assert eligible(data(0.89))
    assert not eligible(data(0.90))
    assert not eligible({**data(0.20), "split": "test"})
    assert not eligible({})
    assert run(data(1.0), Path("work/unused"))["status"] == "NOT_RUN"


def test_chia_theo_ma():
    rows = [{"code": f"C{i}", "n": n} for i in range(10) for n in range(5)]
    train, valid = group_split(rows)
    assert len(train) == 40 and len(valid) == 10
    assert not {x["code"] for x in train} & {x["code"] for x in valid}


def test_dev_khong_chay_de_hoac_ghi_lai(tmp_path):
    (tmp_path / "run.json").write_text('{"split":"dev"}', encoding="utf8")
    for resume in (False, True):
        with pytest.raises(RuntimeError):
            evaluate("dev", "bm25", "none", tmp_path, "D", resume=resume)
