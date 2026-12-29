"""Các lỗi dễ bỏ sót khi đối chiếu phản hồi của ứng dụng với danh mục."""

from src.base import tokens
from tools.check_catalog import Case, cases, problems


def test_titles_and_queries_are_independent():
    titles, queries = {}, {}
    for case in cases():
        if case.kind == "code":
            continue
        target = titles if case.kind == "title" else queries
        key = case.model, case.book, case.row["topic"]
        assert key not in target
        target[key] = tokens(case.query)
    assert titles and titles.keys() == queries.keys()
    assert all(titles[k] != queries[k] for k in titles)
    expanded = {
        (c.model, c.book, c.row["topic"], c.query)
        for c in cases(all_queries=True)
        if c.kind == "query"
    }
    assert len(expanded) > len(queries)
    assert all(tokens(q) != titles[m, b, t] for m, b, t, q in expanded)


def test_same_page_wrong_answer_or_model():
    row = {"topic": "Chỉ vắt", "answer": "Bấm Vắt.", "page": 8}
    case = Case(
        "title", "M01", "sach", "https://example.org/sach.pdf", row["topic"], row
    )
    reply = {
        "status": "guide",
        "text": "Chỉ vắt · Hãng M01\nBấm Vắt.",
        "model": "M01",
        "danger": False,
        "refs": [{"title": "HDSD M01", "page": 8, "url": case.url + "#page=8"}],
    }
    assert not list(problems(case, reply))
    assert "answer" in problems(case, {**reply, "text": "Chỉ vắt · Hãng M01\nBấm Giũ."})
    assert "model" in problems(case, {**reply, "model": "M02"})
    foreign = {**reply["refs"][0], "url": "https://example.org/sach-khac.pdf#page=8"}
    assert "source" in problems(case, {**reply, "refs": [foreign]})


def test_code_checks_extra_pages_and_stop_warnings():
    row = {
        "code": "A1",
        "meaning": "Báo tràn",
        "fix_level": "goi_tho",
        "page": 18,
        "other_pages": [20],
        "danger": 1,
        "water": 1,
    }
    case = Case(
        "code", "M01", "sach", "https://example.org/sach.pdf", "báo lỗi A1", row
    )
    reply = {
        "status": "answer",
        "text": (
            "A1 · Báo tràn\nTránh chạm vào máy. Chỉ ngắt nguồn khi an toàn, gọi thợ.\n"
            "Khóa vòi cấp nước nếu an toàn."
        ),
        "model": "M01",
        "danger": True,
        "can_follow": False,
        "level": "goi_tho",
        "refs": [
            {"title": "HDSD M01", "page": p, "url": f"{case.url}#page={p}"}
            for p in (18, 20)
        ],
    }
    assert not list(problems(case, reply))
    assert "pages" in problems(case, {**reply, "refs": reply["refs"][:1]})
    assert "code_or_meaning" in problems(
        case, {**reply, "text": reply["text"].replace("A1", "A10")}
    )
    assert "unsafe_step" in problems(case, {**reply, "can_follow": True})
    missing = {**reply, "danger": False, "text": "A1 · Báo tràn"}
    assert {"danger", "stop_warning", "water_warning"} <= set(problems(case, missing))
