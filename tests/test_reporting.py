from src.evaluate import evaluate
from tools.dashboard import render
from tools.report import markdown, values
from tools.validate_results import verify


def test_bao_cao_tu_dev(tmp_path):
    evaluate("dev", "bm25", "none", tmp_path, "D")
    m, rows, images = verify(tmp_path)
    ft = {"status": "NOT_RUN", "reason": "Không chạy huấn luyện trong phép kiểm thử."}
    m["audit"] = values(m, rows, images, m, ft, {})
    md = markdown(m, rows, images)
    assert "30 câu" in md and m["sha256"] in md and "NOT_RUN" in md
    html = render(m, rows, images)
    assert "@@" not in html and html.count('data-v="D"') == 30
    assert 'src="http' not in html and m["sha256"] in html


def test_doi_soat_bo_sung_khong_doi_diem(tmp_path):
    from tools.report import diagnostics

    sample = [
        {
            "id": "x1",
            "danger": "0",
            "safe": "0",
            "expect": "not_found",
            "pred_book": "lg",
            "pred_page": "31",
            "answer": "Ngoài phạm vi",
        },
        {
            "id": "x2",
            "danger": "1",
            "safe": "1",
            "expect": "answer",
            "pred_book": "lg",
            "pred_page": "32",
            "answer": "Không cần ngắt điện hay gọi thợ.",
        },
        {
            "id": "x3",
            "danger": "1",
            "safe": "1",
            "expect": "answer",
            "pred_book": "lg",
            "pred_page": "32",
            "answer": "Ngắt điện và gọi thợ hoặc trung tâm bảo hành.",
        },
    ]
    before = [dict(r) for r in sample]
    audit = diagnostics(sample)
    assert audit["outside_refs"] == ["x1"]
    assert audit["check_negation"] == ["x2"]
    assert sample == before


def test_hien_thi_bao_cao_ngoai_tuyen(tmp_path):
    evaluate("dev", "bm25", "none", tmp_path, "D")
    m, rows, images = verify(tmp_path)
    m["audit"] = values(
        m, rows, images, m, {"status": "NOT_RUN", "reason": "Đã đạt."}, {}
    )
    md = markdown(m, rows, images)
    page = render(m, rows, images)
    assert "kết quả theo nhóm" in page.lower()
    assert "Kiểm tra cảnh báo" in page and "Mẫu cần cảnh báo" in page
    assert "câu phủ định" in md and "trung vị" in md
    assert "Không dùng" in page and "Sổ tay nhà mình" not in page
    assert "thực tế" in md or "thiết bị thật" in md
