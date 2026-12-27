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
