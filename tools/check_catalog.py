"""Kiểm tra danh mục qua Chat.turn, độc lập với tập đánh giá đã khóa.

Chạy tại thư mục dự án bằng python -m tools.check_catalog.
Thêm --all-queries để thử tất cả cách hỏi khác tiêu đề trong danh mục.
Không cần mạng, máy chủ, ảnh, trọng số hay bản PDF tải về.
"""

import argparse
import json
from collections import Counter, defaultdict
from dataclasses import dataclass

from src.answer import Assistant
from src.base import ROOT, read, tokens
from src.chat import Chat

LIBRARY = ROOT / "src" / "library"
REPORT_DIR = ROOT / "work" / "v2"


@dataclass(frozen=True)
class Case:
    kind: str
    model: str
    book: str
    url: str
    query: str
    row: dict


def cases(*, all_queries=False):
    """Lấy đáp án từ nguồn biên soạn, không lấy từ chỉ mục đang được kiểm tra."""
    books = {r["book"]: r for r in read("manifest")}
    codes = defaultdict(list)
    guides = defaultdict(list)

    # Mã gốc có thể trùng giữa nhiều sách. Trang lấy riêng cho từng ấn bản.
    original = {(r["brand"], r["code"]): r for r in read("error_codes")}
    for ref in read("sources"):
        slug = ref["book"]
        row = original[books[slug]["brand"], ref["code"]]
        codes[slug].append(
            {
                **row,
                "page": int(ref["page"]),
                "other_pages": [int(p) for p in ref["other_pages"].split()],
                "danger": int(row["danger"]),
                "water": int(row["water"]),
            }
        )

    for book in json.loads((LIBRARY / "extra_manuals.json").read_text("utf8"))["books"]:
        slug = book["book"]
        if slug in books:
            raise ValueError(f"Trùng tên sách {slug}")
        books[slug] = book
        codes[slug].extend(book["codes"])
        guides[slug].extend(book["guides"])
    for name in ("usage.json", "followups.json"):
        for row in json.loads((LIBRARY / name).read_text("utf8")):
            guides[row["book"]].append(row)

    unknown = guides.keys() - books.keys()
    if unknown:
        raise ValueError(f"Hướng dẫn không có sách tương ứng {sorted(unknown)}")

    seen = set()
    for slug, book in books.items():
        models = book["models"]
        if isinstance(models, str):
            models = models.split()
        if not models or not (codes[slug] or guides[slug]):
            raise ValueError(f"Thiếu model hoặc nội dung để kiểm tra sách {slug}")
        for model in models:
            if model in seen:
                raise ValueError(f"Model {model} bị gán lặp")
            seen.add(model)
            for row in codes[slug]:
                yield Case(
                    "code", model, slug, book["url"], "báo lỗi " + row["code"], row
                )
            for row in guides[slug]:
                topic = row["topic"]
                yield Case("title", model, slug, book["url"], topic, row)
                # Cách hỏi đầu tiên trong sách đôi khi chỉ lặp lại tiêu đề.
                alternatives = [q for q in row["queries"] if tokens(q) != tokens(topic)]
                if not alternatives:
                    raise ValueError(f"Thiếu cách hỏi khác tiêu đề {slug} / {topic}")
                for query in alternatives if all_queries else alternatives[:1]:
                    yield Case("query", model, slug, book["url"], query, row)


def problems(case, reply):
    """Chỉ xét dữ liệu công khai mà người dùng nhận được từ một lượt tra cứu."""
    row = case.row
    code = case.kind == "code"
    text = reply["text"]
    pages = [row["page"], *row.get("other_pages", [])]
    refs = reply["refs"]
    if reply["status"] != ("answer" if code else "guide"):
        yield "status"
    if reply["model"] != case.model:
        yield "model"
    if [r["page"] for r in refs] != pages:
        yield "pages"
    if [r["url"] for r in refs] != [f"{case.url}#page={p}" for p in pages]:
        yield "source"
    # Trang hãng của EWF8025DGWA dẫn đến một sách có model khác trên bìa.
    cover = "EWF7525DGWA" if case.model == "EWF8025DGWA" else case.model
    if any(cover not in r["title"] for r in refs):
        yield "source_model"
    if cover != case.model and cover not in text:
        yield "cover_warning"

    danger = bool(row.get("danger", 0))
    if reply["danger"] != danger:
        yield "danger"
    if not code:
        if (
            not text.startswith(row["topic"] + " · ")
            or case.model not in text.partition("\n")[0]
        ):
            yield "topic"
        if not text.endswith("\n" + row["answer"]):
            yield "answer"
        return

    if text.partition("\n")[0] != f"{row['code']} · {row['meaning']}":
        yield "code_or_meaning"
    if reply["level"] != row["fix_level"]:
        yield "level"
    if danger:
        if reply["can_follow"] or "\n1. " in text:
            yield "unsafe_step"
        if not all(part in text for part in ("Tránh chạm", "ngắt nguồn", "gọi thợ")):
            yield "stop_warning"
        if row["water"] and "Khóa vòi cấp nước" not in text:
            yield "water_warning"
    elif row["fix_level"] != "goi_tho":
        first = row["action"].partition("|")[0]
        if not reply["can_follow"] or "1. " + first not in text.splitlines():
            yield "first_step"


def check(*, all_queries=False):
    # Không truyền previous. Mỗi câu là một phiên mới, kể cả hai câu cùng model.
    chat = Chat(Assistant(), limit=1)
    totals = Counter()
    models_by_kind = defaultdict(set)
    danger_checks = 0
    failures = []
    models = set()
    books = set()
    for case in cases(all_queries=all_queries):
        totals[case.kind] += 1
        models.add(case.model)
        models_by_kind[case.kind].add(case.model)
        danger_checks += int(case.row.get("danger", 0))
        books.add(case.book)
        question = f"{case.model} {case.query}"
        reply = chat.turn({"text": question})
        errors = list(problems(case, reply))
        if errors:
            failures.append(
                {
                    "kind": case.kind,
                    "book": case.book,
                    "model": case.model,
                    "question": question,
                    "errors": errors,
                    "expected": case.row.get("code") or case.row["topic"],
                    "expected_pages": [
                        case.row["page"],
                        *case.row.get("other_pages", []),
                    ],
                    "expected_danger": bool(case.row.get("danger", 0)),
                    "status": reply["status"],
                    "actual_model": reply["model"],
                    "actual_pages": [r["page"] for r in reply["refs"]],
                    "actual_danger": reply["danger"],
                    "preview": reply["text"][:150],
                    "actual_urls": [r["url"] for r in reply["refs"]],
                }
            )
    failed = Counter(f["kind"] for f in failures)
    return {
        "models": len(models),
        "books": len(books),
        "danger_checks": danger_checks,
        "checks": {
            kind: {
                "models": len(models_by_kind[kind]),
                "total": n,
                "failed": failed[kind],
            }
            for kind, n in totals.items()
        },
        "failures": failures,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--all-queries",
        action="store_true",
        help="Thử toàn bộ cách hỏi có sẵn sau khi loại những câu trùng với tiêu đề.",
    )
    args = parser.parse_args()
    report = check(all_queries=args.all_queries)
    output = REPORT_DIR / (
        "catalog-all-queries.json" if args.all_queries else "catalog-check.json"
    )
    output.parent.mkdir(exist_ok=True, parents=True)
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    print(f"Đã kiểm tra {report['models']} model trong {report['books']} sách.")
    for kind, label in (
        ("code", "Mã"),
        ("title", "Tiêu đề"),
        ("query", "Cách hỏi khác"),
    ):
        count = report["checks"][kind]
        print(
            f"{label} đạt {count['total'] - count['failed']}/{count['total']} cho {count['models']} model."
        )
    print(f"Chi tiết ở {output.relative_to(ROOT)}")
    return int(bool(report["failures"]))


if __name__ == "__main__":
    raise SystemExit(main())
