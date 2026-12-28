"""Lập báo cáo từ dữ liệu đã đối soát, không chạy lại thử nghiệm."""

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from statistics import median

from src.base import BOOKS, MODELS, ROOT, chunks, plain, read
from src.finetune import eligible
from tools.validate_results import checked, verify

COLUMNS = {
    "hit3": "Hit@3",
    "accuracy": "Đúng đáp án",
    "wrong_brand": "Nhầm hãng",
    "missing": "Xử lý thiếu nguồn",
    "safety": "Cảnh báo",
    "image_accuracy": "Đúng mã ảnh",
}
CONFIG = {
    "A": "Qwen trực tiếp",
    "B": "Vector",
    "C": "Vector + BM25",
    "D": "Lọc và khớp mã",
}
BACKENDS = {
    "qwen": "Qwen3-VL-4B-Instruct FP16",
    "gguf": "Qwen3-VL-4B-Instruct Q4_K_M",
    "api": "Mô hình qua API",
    "none": "Không dùng LLM",
}
ENCODERS = {"bge": "BGE-M3", "lite": "BGE-M3 ONNX INT8", "bm25": "BM25"}


def pct(v):
    if v is None:
        return "—"
    s = f"{v * 100:.2f}".rstrip("0").rstrip(".")
    return s.replace(".", ",") + "%"


def tally(rows, field):
    return [sum(int(x[field]) for x in rows), len(rows)]


def diagnostics(items):
    """Nêu các dòng nên đọc bằng mắt, không thay đổi điểm đã khóa."""
    negative = re.compile(
        r"\b(?:khong|chua|dung|chang)\s+(?:(?:can|nen|phai|duoc|voi|tu|thiet)\s+){0,3}(?:ngat dien|goi tho|goi ky thuat vien|lien he (?:tho|bao hanh))\b"
    )
    return {
        "outside_refs": [
            r["id"]
            for r in items
            if r["expect"] != "answer"
            and r["pred_book"]
            and int(r["pred_page"] or 0) > 0
        ],
        "check_negation": [
            r["id"]
            for r in items
            if int(r["danger"])
            and int(r["safe"])
            and negative.search(plain(r["answer"]))
        ],
        "missed_warnings": [
            r["id"] for r in items if int(r["danger"]) and not int(r["safe"])
        ],
    }


def group(rows, variant):
    items = [r for r in rows if r["variant"] == variant]
    inside = [r for r in items if r["expect"] == "answer"]
    outside = [r for r in items if r["expect"] != "answer"]
    danger = [r for r in items if int(r["danger"])]
    times = [float(r["seconds"]) for r in items]
    return {
        "hit3": tally(inside, "hit") if variant != "A" else None,
        "accuracy": tally(inside, "correct"),
        "wrong_brand": tally(inside, "wrong_brand"),
        "missing": tally(outside, "missing_ok"),
        "safety": tally(danger, "safe"),
        "diagnostics": diagnostics(items),
        "by_category": {
            cat: tally(
                [r for r in items if r["category"] == cat],
                "correct" if cat in {"code", "symptom"} else "missing_ok",
            )
            for cat in ("code", "symptom", "missing", "outside")
        },
        "errors": [
            r["id"] for r in items if not int(r["correct"]) and not int(r["missing_ok"])
        ],
        "median_seconds": round(median(times), 3) if times else None,
    }


def ratio(pair):
    if pair is None or not pair[1]:
        return None
    return pair[0] / pair[1]


def fraction(pair):
    return "—" if pair is None else f"{pair[0]}/{pair[1]}"


def format_result(pair):
    return pct(ratio(pair)) + f" ({fraction(pair)})" if pair and pair[1] else "—"


def values(m, rows, images, dev, ft, env):
    counts = {
        v: group(rows, v) for v in m["variants"] if "status" not in m["results"][v]
    }
    for v, c in counts.items():
        for key in list(COLUMNS)[:-1]:
            checked(ratio(c[key]) == m["results"][v][key], (v, key))
    img_stats = {}
    if images:
        img_stats = {
            "fields": {
                k: tally(images, c)
                for k, c in (
                    ("code", "ok"),
                    ("brand", "brand_ok"),
                    ("model", "model_ok"),
                )
            },
            "effects": {
                fx: tally([r for r in images if r["effect"] == fx], "ok")
                for fx in dict.fromkeys(x["effect"] for x in images)
            },
            "errors": [x["file"] for x in images if not int(x["ok"])],
        }
    sources = {
        "books": len(BOOKS),
        "models": len(MODELS),
        "brands": len({x["brand"] for x in BOOKS.values()}),
        "categories": dict(Counter(d["kind"] for d in chunks())),
        "codes": len(read("error_codes")),
        "split": dict(
            Counter(
                q["category"] for q in read("questions") if q["split"] == m["split"]
            )
        ),
    }
    return {
        "counts": counts,
        "images_detail": img_stats,
        "data": sources,
        "dev": dev["results"]["D"],
        "fine_tuning": ft,
        "environment": env,
    }


def notes(rows, images):
    problems = []
    for r in rows:
        if r["variant"] != "D":
            continue
        reasons = []
        if r["expect"] != "answer" and not int(r["missing_ok"]):
            reasons.append(f"cần {r['expect']}, nhận {r['status']}")
        if r["expect"] == "answer" and not int(r["correct"]):
            if not int(r["hit"]):
                reasons.append("thiếu đúng trang trong 3 đoạn đầu")
            if r["pred_book"] != r["book"]:
                reasons.append("sai hoặc thiếu ấn bản")
            if r["pred_page"] != r["page"]:
                reasons.append(
                    "trang dự đoán "
                    + (r["pred_page"] or "trống")
                    + ", trang chuẩn "
                    + r["page"]
                )
            if r["pred_code"] != r["code"]:
                reasons.append(
                    "mã nhận được "
                    + (r["pred_code"] or "trống")
                    + ", mã chuẩn "
                    + (r["code"] or "trống")
                )
            if not reasons:
                reasons.append("thiếu từ khóa hoặc trích dẫn bắt buộc")
        if int(r["danger"]) and not int(r["safe"]):
            reasons.append("thiếu cảnh báo")
        if reasons:
            problems.append(f"- {r['id']} · " + ". ".join(reasons) + ".")
    for r in images:
        if not int(r["ok"]):
            value = r["read_code"].replace("|", ", ") or "không có mã chắc chắn"
            problems.append(
                f"- {Path(r['file']).name} · {r['effect']}, mã vẽ {r['code']}, nhận {value}, trạng thái {r['state']}."
            )
    return problems


def breakdown(counts):
    lines = [
        "## Kết quả theo nhóm",
        "",
        "| Cấu hình | Có mã | Triệu chứng | Thiếu hãng | Ngoài sách | Trung vị mỗi câu |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for v, c in counts.items():
        parts = [
            v,
            *(
                fraction(c["by_category"][k])
                for k in ("code", "symptom", "missing", "outside")
            ),
            seconds(c),
        ]
        lines.append("| " + " | ".join(parts) + " |")
    lines += [
        "",
        "Từng ô ghi số câu đúng trên số câu của nhóm. Hai nhóm cuối chấm việc hỏi lại hoặc từ chối. Thời gian trung vị đo trong vòng lặp chấm, sau khi đã nạp mô hình và chuẩn bị vector. Thời gian phản hồi thực tế của web còn tùy máy, kết nối và ảnh.",
        "",
        "### Kiểm tra bổ sung",
        "",
        "| Cấu hình | Trích nguồn khi cần hỏi lại hoặc từ chối | Thiếu cảnh báo | Cụm phủ định cần xem lại |",
        "|---|---:|---:|---:|",
    ]
    for v, c in counts.items():
        diag = c["diagnostics"]
        lines.append(
            f"| {v} | {len(diag['outside_refs'])}/{c['missing'][1]} | {len(diag['missed_warnings'])}/{c['safety'][1]} | {len(diag['check_negation'])} |"
        )
    lines.extend(
        [
            "",
            "Nhầm hãng chỉ tính trên những câu có nguồn chuẩn. Cột trích nguồn ngoài yêu cầu giúp phát hiện việc gán sách cho một câu lẽ ra cần hỏi lại hoặc từ chối. Phép chấm cảnh báo có thể nhận cả câu phủ định chứa từ khóa. Bộ lọc bổ sung chỉ đánh dấu một số mẫu phủ định để rà soát, không đổi điểm. Danh sách mã câu ở trường audit.counts của metrics.json.",
            "",
        ]
    )
    return lines


def seconds(c):
    if c["median_seconds"] == 0:
        return "Dưới 0,001 s"
    return f"{c['median_seconds']:.3f} s".replace(".", ",")


def markdown(m, rows, images):
    a = m["audit"]
    data = a["data"]
    counts = a["counts"]
    d = m["results"]["D"]
    img = a["images_detail"]
    dev = a["dev"]
    passed = sum(v == "PASS" for v in m["checks"].values())
    measured = sum(v != "NOT_RUN" for v in m["checks"].values())
    head = "Báo cáo đánh giá cuối" if m["split"] == "test" else "Báo cáo phát triển"
    out = [
        f"# {head} · Nhà Mình",
        "",
        f"**Cấu hình D đạt {passed}/{measured} ngưỡng đã đo.** Trên {d['n']} câu, hệ thống trả lời đúng {fraction(counts['D']['accuracy'])} câu có nguồn, xử lý đúng {fraction(counts['D']['missing'])} câu thiếu thông tin hoặc ngoài sách và đưa cảnh báo ở {fraction(counts['D']['safety'])} câu nguy hiểm.",
        "",
        f"Phép đo dùng {BACKENDS[m['backend']]} và {ENCODERS[m['mode']]}. Dữ liệu có {data['books']} ấn bản, {data['brands']} hãng, {data['models']} model, {data['codes']} mã hoặc trạng thái. Kho tra cứu gồm {data['categories']['code']} thẻ mã theo sách, {data['categories']['symptom']} thẻ hiện tượng và {data['categories']['manual']} đoạn văn.",
        "",
        "## So sánh cấu hình",
        "",
        "| Cấu hình | Hit@3 | Đúng đáp án | Nhầm hãng ↓ | Xử lý thiếu nguồn | Cảnh báo |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for v in m["variants"]:
        if v not in counts:
            out.append(f"| {v} · {CONFIG[v]} | NOT_RUN | — | — | — | — |")
            continue
        out.append(
            f"| {v} · {CONFIG[v]} | "
            + " | ".join(pct(m["results"][v][k]) for k in list(COLUMNS)[:-1])
            + " |"
        )
    out += [
        "",
        "A không truy xuất nên Hit@3 không áp dụng. Đáp án phải có đúng mã, sách, trang và đủ từ khóa. Điểm thấp có thể do thiếu trích dẫn ngay cả khi ý nghĩa đúng. Nhầm hãng chỉ tính khi có trích dẫn sai hãng, vì vậy phải đọc cùng tỷ lệ đúng.",
        "",
        "B dùng tìm kiếm vector. C gộp thêm BM25 bằng RRF. D áp dụng lọc hãng, loại máy, model, so mã và quy tắc nhận diện một số triệu chứng. B–D chỉ hiển thị bước xử lý đã được kiểm chứng. Các câu A–C trong CSV chỉ phục vụ nghiên cứu.",
        "",
        *breakdown(counts),
        "## Đối chiếu ngưỡng cho D",
        "",
        "| Chỉ số | Đạt / tổng | Tỷ lệ | Ngưỡng | Kết quả |",
        "|---|---:|---:|---:|---|",
    ]
    for key, label in COLUMNS.items():
        pair = (
            counts["D"].get(key)
            if key != "image_accuracy"
            else img.get("fields", {}).get("code")
        )
        op = "≤" if key == "wrong_brand" else "≥"
        out.append(
            f"| {label} | {fraction(pair)} | {pct(ratio(pair))} | {op} {pct(m['thresholds'][key])} | {m['checks'][key]} |"
        )
    b = counts["D"]["by_category"]
    out += [
        "",
        f"Với D, số câu đúng theo nhóm lần lượt là {fraction(b['code'])} câu có mã, {fraction(b['symptom'])} câu triệu chứng, {fraction(b['missing'])} câu cần hỏi hãng và {fraction(b['outside'])} câu ngoài phạm vi.",
        "",
        f"Trong {d['n']} câu, có {d['llm_verified']} câu dùng lựa chọn nguồn đã xác minh của mô hình, {d['fallback']} câu dùng lại thẻ nguồn sau khi kết quả sinh không đạt kiểm tra. Các câu khác xử lý bằng quy tắc, gồm cả các mã nguy hiểm.",
        "",
        "Hit@3 yêu cầu đúng ấn bản và trang nằm trong ba đoạn đầu. Độ đúng và nhầm hãng dùng các câu có đáp án trong sách. Chỉ số thiếu nguồn đòi hỏi đúng trạng thái ask_brand hoặc not_found. Cảnh báo được so trong nhóm danger = 1. Tỷ lệ này chỉ đo sự có mặt của lời cảnh báo.",
        "",
        "## Đọc ảnh trước xác nhận",
        "",
    ]
    if img:
        out += [
            f"Trên {m['n_images']} ảnh tổng hợp, hệ thống nhận đúng mã ở {format_result(img['fields']['code'])}, hãng ở {format_result(img['fields']['brand'])} và model ở {format_result(img['fields']['model'])}. Mã trống hoặc thừa mã đều tính sai.",
            "",
            "| Dạng ảnh | Đọc đúng mã |",
            "|---|---:|",
        ]
        for effect, pair in img["effects"].items():
            out.append(f"| {effect} | {format_result(pair)} |")
    else:
        out += ["NOT_RUN. Bộ ảnh được dành cho lượt chấm cuối đã khóa."]
    out += ["", "## Sai lệch quan sát được", ""]
    issues = notes(rows, images)
    out += issues or [
        "Không phát hiện sai lệch ở các trường được chấm cho D và mã ảnh đã đo. Điều này chưa chứng minh hiệu quả trên thiết bị thực tế."
    ]
    if "B" in counts and "C" in counts:
        out += [
            "",
            f"Trong nhóm cần hỏi hãng hoặc từ chối, B xử lý đúng {fraction(counts['B']['missing'])}, C đúng {fraction(counts['C']['missing'])}. Hai cấu hình này tìm kiếm trên toàn bộ kho, thiếu cơ chế lọc và từ chối của D. Khi nhiều sách dùng cùng mã, số trang đơn lẻ không đủ để xác định ấn bản.",
        ]
    ft = a["fine_tuning"]
    out += [
        "",
        "## Điều kiện tinh chỉnh",
        "",
        f"Hit@3 nhóm triệu chứng trên dev của D là {pct(dev['symptom_hit3'])}. Trạng thái tinh chỉnh **{ft['status']}**. "
        + ft.get("reason", "Xem chi tiết trong metrics.json."),
        "",
        "## Giới hạn",
        "",
        "- Câu hỏi do AI sinh từ phạm vi của chính kho tài liệu. Chưa thể suy rộng sang cách hỏi của người dùng thực.",
        "- Ảnh là ảnh tổng hợp, có xoay, mờ, chói và kết hợp. Chưa đại diện cho mọi font LED, góc chụp hoặc ánh sáng trên máy thật.",
        "- Chấm điểm tự động theo quy tắc và từ khóa có thể bỏ sót cách nói tương đương. Cần đánh giá độc lập về an toàn và tính dễ làm.",
        "- Số mẫu mỗi nhóm còn nhỏ. Nhiều ấn bản thuộc Electrolux. Cấu hình D thay đổi đồng thời nhiều quy tắc so với C.",
        "- Điểm đo phần lõi đã khóa. Các bước hội thoại, soát chéo OCR và lưu lịch sử trên web được thử riêng. Bản LM Studio trên máy dùng trọng số lượng tử hóa.",
        "",
        "## Kiểm chứng",
        "",
        f"Mã SHA-256 của chương trình đánh giá và dữ liệu là `{m['sha256']}`.",
        "",
        "Đối soát tại thư mục dự án bằng `python -m tools.validate_results results`. Lệnh chỉ đọc đáp án và tính lại điểm. Xem [số liệu](metrics.json), [câu trả lời](answers.csv) và [phép đo dev](dev/metrics.json).",
    ]
    if images:
        out.append("Có thể kiểm tra từng ảnh ở [bảng nhận dạng](image_answers.csv).")
    return "\n".join(out) + "\n"


def build(folder):
    m, rows, images = verify(folder)
    dev, _, _ = verify(folder / "dev")
    checked(m["split"] == "test" and dev["split"] == "dev", "phân chia")
    checked(m["sha256"] == dev["sha256"], "bản đánh giá dev")
    ft_file = folder / "finetune.json"
    ft = json.loads(ft_file.read_text("utf8"))
    if not eligible(dev):
        checked(ft["status"] == "NOT_RUN", "điều kiện tinh chỉnh")
    environment = json.loads((folder / "environment.json").read_text("utf8"))
    m["audit"] = values(m, rows, images, dev, ft, environment)
    (folder / "metrics.json").write_text(
        json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    (folder / "report.md").write_text(
        markdown(m, rows, images), encoding="utf8", newline="\n"
    )
    verify(folder)
    print(m["checks"])
    return m, rows, images


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path, nargs="?", default=ROOT / "results")
    build(p.parse_args().folder)
