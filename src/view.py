"""Nội dung tĩnh và thẻ kết quả. Luôn thoát HTML từ dữ liệu."""

import re
from html import escape as esc

from .base import BOOKS, MODELS, read
from .providers import NAMES

ICON = """<svg viewBox="0 0 40 40" width="39" height="39" fill="none" aria-hidden="true"><rect width="40" height="40" rx="12" fill="#07695f"/><path d="M8 12q6-1 12 3 6-4 12-3v16q-6-1-12 2-6-3-12-2zM20 15v15" stroke="#e5fff7" stroke-width="2" stroke-linejoin="round"/><circle cx="28" cy="12" r="5" fill="#ffb862" stroke="#07695f" stroke-width="2"/></svg>"""
ILLUSTRATION = """<svg viewBox="0 0 380 158" role="img" aria-label="Máy giặt, máy lạnh và sách mở" width="350" style="max-width:95%">
<defs><pattern id="dots" width="10" height="10" patternUnits="userSpaceOnUse"><circle fill="#8bc7b5" opacity=".68" cx="5" cy="5" r="1"/></pattern></defs>
<circle cx="184" cy="78" r="75" fill="#def1e8"/><rect x="49" y="20" width="281" height="112" fill="url(#dots)"/>
<g stroke="#18574f" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">
<path d="M33 142H346" opacity=".35"/><rect x="70" y="23" width="99" height="119" rx="9" fill="#b6ddce"/><rect x="64" y="23" width="96" height="119" rx="8" fill="#fffef9"/><path d="M64 49H160"/><path d="M74 33h22v6H74z" fill="#d9e7e1"/><circle cx="111" cy="36" r="6" fill="#d6e8e1"/><rect x="128" y="32" width="22" height="8" rx="2" fill="#164c46"/><path d="M133 36h4m5 0h3" stroke="#f9bd67"/>
<circle cx="112" cy="93" r="33" fill="#9acebc"/><circle cx="112" cy="93" r="27" fill="#244e4a"/><path d="M87 91q12-7 25 1t25-1a25 25 0 0 1-50 0" fill="#72c0ad" stroke="#90d5bf"/><path fill="none" d="M95 83q3-7 12-10" stroke="white"/>
<rect x="192" y="28" width="144" height="50" rx="10" fill="#a0cfbe"/><rect x="188" y="23" width="146" height="48" rx="9" fill="#fffefa"/><path d="M199 60h124l-4 11H203z" fill="#a4cfbf"/><path d="M205 65h110m-9-27h11"/><circle cx="299" cy="38" r="2" stroke="#df8c33"/>
<path fill="none" d="M237 81q-2 14-20 13m45-13q-3 19-26 22m51-22q-3 22-17 27" stroke="#69ad9d"/>
<path d="M151 109q28-4 57 6 29-10 57-6l10 30q-37-3-67 5-30-8-67-5z" fill="#efb161"/><path d="m149 132 9-30q26-3 50 9 23-12 50-9l9 30q-33-3-59 8-25-11-59-8z" fill="#fffdf6"/><path fill="none" d="M208 111v29m-42-27q16 0 32 6m-34 2q16 0 32 6m22-8q16-6 32-6m-30 14q16-6 32-6" stroke="#579383"/>
<path d="M49 73v14m-7-7h14m244 32v16m-8-8h16m-129-108v9m-4-5h9" stroke="#e99437" stroke-width="3"/></g></svg>"""


def header(mode, backend):
    info = "BGE-M3" if mode != "bm25" else "BM25"
    runtime = NAMES[backend]
    return f"""<header class="mast"><div>{ICON}<b>Sổ tay nhà mình</b></div><span class="engine"><i></i>{info} · {runtime}</span></header>
    <div class="intro"><h1>Thiết bị đang báo gì?</h1><p>Tra mã lỗi máy giặt và điều hòa theo đúng sách hướng dẫn.</p></div>"""


EMPTY = f"""<section class="empty">{ILLUSTRATION}<h2>Đọc đúng mã, xem đúng trang</h2><p>Nhập hãng và mã đang hiển thị, hoặc gửi ảnh bảng điều khiển. Bạn cũng có thể mô tả hiện tượng nếu máy không báo mã.</p>
<div class="stats"><span><b>{len(BOOKS)}</b> cuốn sách</span><span><b>{len(MODELS)}</b> dòng máy</span><span><b>{len(read("error_codes"))}</b> mã &amp; trạng thái</span></div></section>"""


def library():
    return (
        '<div class="books">'
        + "".join(
            f'<a target="_blank" rel="noreferrer noopener" href="{esc(d["url"])}"><b>{d["brand"]} · {d["device"]} ↗</b><span>{esc(d["models"].replace(" ", " · "))}</span></a>'
            for d in BOOKS.values()
        )
        + '</div><p class="note">Số trang tính từ đầu PDF, kể cả bìa. Trang EWF8025DGWA của Electrolux liên kết tới PDF có bìa EWF7525DGWA. Hãy đối chiếu tem máy trước khi thao tác.</p>'
    )


def show(r):
    if not r:
        return EMPTY
    kind = "danger" if r.danger else "normal"
    label = {
        "answer": "Đã đối chiếu sách",
        "ask_brand": "Cần thêm hãng",
        "not_found": "Chưa có nguồn phù hợp",
        "emergency": "Dừng ngay",
        "stop": "Nguy cơ mất an toàn",
        "solved": "Đã ghi nhận",
        "handoff": "Thông tin cho kỹ thuật viên",
        "pending": "Chờ xác nhận",
        "blink": "Kiểm tra đèn báo",
        "pages": "Trang sách liên quan",
    }.get(r.status, "Đối chiếu thông tin")
    if r.danger and r.status == "answer":
        label = "Cần gọi thợ"
    lines = []
    for line in r.text.splitlines():
        if line.startswith("[HDSD"):
            continue
        s = esc(line)
        if re.match(r"^\d+\. ", s):
            number, text = s.split(". ", 1)
            lines.append(f'<div class="step"><span>{number}</span><p>{text}</p></div>')
        elif " · " in s and r.status == "answer":
            lines.append(f"<h2>{s}</h2>")
        elif s and s not in (label,):
            if not lines and r.status == "answer":
                lines.append(f"<h2>{s}</h2>")
            else:
                lines.append(f"<p>{s}</p>")
    if r.danger and r.status == "answer" and r.cards:
        codes = ", ".join(x["code"] or x["meaning"] for x in r.cards)
        summary = " · ".join(v for v in [r.cards[0]["brand"], r.model, codes] if v)
        lines.append(
            f'<div class="service"><b>Thông tin báo cho kỹ thuật viên</b><p>{esc(summary)}</p></div>'
        )
    elif r.status == "answer" and r.model:
        lines.append(f'<p class="modelref">Model đã đối chiếu · {esc(r.model)}</p>')
    if r.method == "offline":
        lines.append(
            '<p class="modelref">Mô hình tạm ngừng. Đang dùng nội dung đã kiểm tra từ sách.</p>'
        )
    refs = []
    for book, p in r.sources:
        m = BOOKS[book]
        title = m["title"]
        if r.model in m["models"].split() and r.model != "EWF8025DGWA":
            title = f"HDSD {m['device']} {m['brand']} · {r.model}"
        refs.append(
            f'<a href="{esc(m["url"])}#page={p}" rel="noreferrer noopener" target="_blank">{esc(title)} · trang {p} ↗</a>'
        )
    source = (
        '<div class="source"><b>Nguồn đối chiếu</b>' + "".join(refs) + "</div>"
        if refs
        else ""
    )
    footer = (
        '<p class="fup">Máy hết lỗi chưa?</p>'
        if r.status == "answer" and not r.danger and r.fix_level != "goi_tho"
        else ""
    )
    return f'<section class="result {kind}"><span class="badge">{label}</span>{"".join(lines)}{source}{footer}</section>'
