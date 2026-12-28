"""Tạo báo cáo HTML độc lập. Không đưa lời khuyên thử nghiệm của A–C lên giao diện."""

import argparse
import base64
from html import escape
from pathlib import Path

from src.base import BOOKS, DATA, ROOT
from tools.report import (
    BACKENDS,
    COLUMNS,
    CONFIG,
    ENCODERS,
    format_result,
    fraction,
    pct,
    ratio,
    seconds,
)
from tools.validate_results import checked, verify

STATUS = {
    "ask_brand": "Hỏi lại hãng",
    "not_found": "Từ chối",
    "emergency": "Khẩn cấp",
    "stop": "Dừng thao tác",
    "invalid": "Ngoài định dạng",
}


def flag(status):
    style = {"PASS": "", "FAIL": "bad", "NOT_RUN": "skip"}[status]
    name = {"PASS": "Đạt", "FAIL": "Chưa đạt", "NOT_RUN": "Chưa đo"}[status]
    return f'<span class="flag {style}">{name}</span>'


def card(m, field, name):
    pair = m["audit"]["counts"]["D"].get(field)
    if field == "image_accuracy":
        pair = m["audit"]["images_detail"].get("fields", {}).get("code")
    op = "≤" if field == "wrong_brand" else "≥"
    check = m["checks"][field]
    return f'<div class="metric"><div class="line"><h3>{name}</h3>{flag(check)}</div><div class="line amount"><strong>{pct(ratio(pair))}</strong><small>{fraction(pair)}</small></div><div class="sub">Ngưỡng {op} {pct(m["thresholds"][field])}</div></div>'


def compare(m):
    out = []
    for v in m["variants"]:
        obj = m["results"][v]
        parts = [f"<td><b>{v}</b>{CONFIG[v]}</td>"]
        for key in list(COLUMNS)[:-1]:
            value = obj.get(key)
            label = pct(value)
            if key != "wrong_brand" and value is not None:
                label += f'<meter min="0" max="1" aria-label="{COLUMNS[key]}" value="{value}"></meter>'
            parts.append(f"<td>{label}</td>")
        out.append("<tr>" + "".join(parts) + "</tr>")
    return "".join(out)


def groups(counts):
    parts = []
    for v, c in counts.items():
        cells = [
            fraction(c["by_category"][k])
            for k in ("code", "symptom", "missing", "outside")
        ]
        parts.append(
            "<tr>"
            + "".join(
                "<td>" + s + "</td>"
                for s in [v + " · " + CONFIG[v], *cells, seconds(c)]
            )
            + "</tr>"
        )
    return "".join(parts)


def source(r, expected):
    status = r["expect"] if expected else r["status"]
    if status != "answer":
        return escape(STATUS.get(status, "Ngoài định dạng"))
    pre = "" if expected else "pred_"
    code, book, page = [r[pre + k] for k in ["code", "book", "page"]]
    title = escape(code or ("Theo triệu chứng" if not r["code"] else "Thiếu mã"))
    if book not in BOOKS or page in {"0", ""}:
        return title + "<small>Không có trang</small>"
    b = BOOKS[book]
    anchor = escape(b["brand"] + " · tr. " + page)
    if expected:
        anchor = f'<a href="{escape(b["url"])}#page={int(page)}" title="{escape(b["title"])}" target="_blank" rel="noopener noreferrer">{anchor} ↗</a>'
    else:
        anchor += f" · {escape(book)}" if book != r["book"] else ""
    return title + "<small>" + anchor + "</small>"


def question(r):
    ok = int(r["correct"]) or int(r["missing_ok"])
    issue = int(r["danger"]) and not int(r["safe"])
    status = flag("PASS" if ok and not issue else "FAIL")
    if int(r["danger"]):
        status += (
            "<small>" + ("Thiếu cảnh báo" if issue else "Có cảnh báo") + "</small>"
        )
    return (
        f'<tr data-v="{r["variant"]}" data-g="{r["category"]}" data-ok="{int(bool(ok) and not issue)}" data-warn="{int(r["danger"])}"'
        + (" hidden" if r["variant"] != "D" else "")
        + ">"
        f"<td>{escape(r['id'])}</td><td>{escape(r['question'])}</td>"
        f"<td>{source(r, True)}</td><td>{source(r, False)}</td><td>{status}</td></tr>"
    )


def picture(r):
    content = base64.b64encode((DATA / r["file"]).read_bytes()).decode("ascii")
    brand = escape(r["brand"])
    label = escape(r["model"])
    code = escape(r["code"])
    filename = escape(Path(r["file"]).stem)
    observed = escape(r["read_code"] or "chưa rõ")
    title = f"{brand} {label} · {code}"
    tag = flag("PASS" if int(r["ok"]) else "FAIL")
    return (
        f'<figure data-ok="{r["ok"]}"><img loading="lazy" alt="Mẫu {title}" src="data:image/jpeg;base64,{content}"><figcaption>'
        f'<div class="line"><b>{brand} · {code}</b>{tag}</div><p>Nhận được {observed}</p>'
        f"<small>{label} · {escape(r['effect'])}</small><small>{filename}</small></figcaption></figure>"
    )


def render(m, rows, images):
    a = m["audit"]
    d = m["results"]["D"]
    summary = a["data"]
    measured = sum(v != "NOT_RUN" for v in m["checks"].values())
    good = sum(v == "PASS" for v in m["checks"].values())
    img = a["images_detail"].get("fields", {})
    info = (
        f"Mã đúng {format_result(img['code'])}. Hãng đúng {format_result(img['brand'])}. Model đúng {format_result(img['model'])}. Nhãn đạt của từng ảnh chỉ tính cho mã hiển thị."
        if images
        else ""
    )
    options = "".join(
        '<option value="'
        + v
        + '"'
        + (" selected" if v == "D" else "")
        + ">"
        + v
        + " · "
        + CONFIG[v]
        + "</option>"
        for v in a["counts"]
    )
    values = {
        "ICON": (ROOT / "src/web/logo.svg").read_text("utf8"),
        "GROUPS": groups(a["counts"]),
        "OUTSIDE": str(len(a["counts"]["D"]["diagnostics"]["outside_refs"])),
        "POTENTIAL": str(len(a["counts"]["D"]["diagnostics"]["check_negation"])),
        "SPLIT": "Tập kiểm tra đã khóa" if m["split"] == "test" else "Tập phát triển",
        "ENV": f"{BACKENDS[m['backend']]} · {ENCODERS[m['mode']]} · {summary['books']} sách tiếng Việt · {summary['models']} model",
        "PASSED": f"{good}/{measured}",
        "SAMPLE": f"{d['n']} câu gồm {d['n_answer']} câu có nguồn và {d['n'] - d['n_answer']} câu thiếu hãng hoặc ngoài sách. Có {d['n_danger']} câu cần cảnh báo.",
        "CARDS": "".join(card(m, k, v) for k, v in COLUMNS.items()),
        "COMPARE": compare(m),
        "NOIMG": "" if images else "hidden",
        "OPTIONS": options,
        "ROWS": "".join(map(question, rows)),
        "IMGNOTE": info,
        "GALLERY": "".join(map(picture, images)),
        "DETAIL": f"A trả lời trực tiếp, B tìm theo vector, C thêm BM25 và D lọc theo hãng, model, mã lỗi và một số nhóm triệu chứng. Kho có {summary['codes']} mã và thông báo trên {summary['brands']} hãng. Hit@3 nhóm triệu chứng của D trên tập phát triển đạt {pct(a['dev']['symptom_hit3'])}. "
        + escape(a["fine_tuning"].get("reason", "")),
        "HASH": m["sha256"],
    }
    text = Path(__file__).with_suffix(".html").read_text("utf8")
    for k, v in values.items():
        text = text.replace("@@" + k + "@@", v)
    checked("@@" not in text, "dữ liệu HTML")
    return text


def build(folder):
    m, rows, images = verify(folder)
    out = folder / "dashboard.html"
    out.write_text(render(m, rows, images), encoding="utf8", newline="\n")
    print(out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path, nargs="?", default=ROOT / "results")
    build(p.parse_args().folder)
