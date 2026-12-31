"""Tên máy và tài liệu tham khảo theo đúng mã trên nhãn, không suy mã từ kiểu dáng."""

import json
import re
from pathlib import Path

from .catalog import BOOKS, MODELS

PRODUCTS = {
    entry["model"]: entry
    for entry in json.loads(
        (Path(__file__).parent / "library/devices.json").read_text("utf8")
    )
}
TOKEN = re.compile(r"(?<![\w./-])[A-Z0-9]+(?:[./-][A-Z0-9]+)*(?!\w|[/-]|\.\w)")


def find_models(text):
    return {m[0] for m in TOKEN.finditer(text.upper()) if m[0] in PRODUCTS}


def verified_book(model):
    """Ngoại lệ hậu tố thị trường Việt Nam đã có trong bộ tra cứu Samsung."""
    if model in MODELS:
        return MODELS[model]
    if model.endswith("SV"):
        code = model.removesuffix("SV").removesuffix("/")
        book = MODELS.get(code)
        if book and BOOKS[book]["brand"] == "Samsung":
            return book
    return ""


def on_label(fields):
    found = set()
    for text, confidence in fields:
        if confidence >= 0.90:
            value = re.sub(
                r"^(?:MODEL(?:NO)?|MÃ MÁY)\s*[:.#-]?\s*", "", text.upper().strip()
            )
            if value in PRODUCTS:
                found.add(value)
    return found


def for_web():
    items = []
    for model, r in PRODUCTS.items():
        item = {k: v for k, v in r.items() if k not in {"pdf_sha256", "image_source"}}
        if verified_book(model):
            item["lookup"] = (
                model if model in MODELS else model.removesuffix("SV").removesuffix("/")
            )
        items.append(item)
    return items
