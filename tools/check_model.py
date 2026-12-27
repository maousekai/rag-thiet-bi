"""Đo đường truyền văn bản và ảnh mẫu độc lập với bộ đánh giá."""

import argparse
import json
from time import perf_counter

from PIL import Image

from src.answer import Assistant
from src.base import ROOT
from src.providers import connect
from src.vision import read_image


def smoke(backend):
    llm = connect(backend)
    tic = perf_counter()
    reply = Assistant(llm=llm).ask("Máy giặt Samsung 4C")
    text_s = round(perf_counter() - tic, 2)
    print("Samsung", reply.code, reply.page, reply.method, text_s, flush=True)
    tic = perf_counter()
    with Image.open(ROOT / "examples/panel.png") as example:
        panel = read_image(example, llm)
    record = {
        "backend": backend,
        "example": "examples/panel.png",
        "text_method": reply.method,
        "text_code": reply.code,
        "page": reply.page,
        "text_seconds": text_s,
        "brand": panel.brand,
        "model": panel.model,
        "codes": panel.codes,
        "status": panel.status,
        "photo_seconds": round(perf_counter() - tic, 2),
    }
    print(json.dumps(record, ensure_ascii=False, indent=2), flush=True)
    if (
        reply.page != 47
        or reply.code != "4C"
        or panel.brand != "LG"
        or panel.codes != ["DE"]
        or panel.status != "confirm"
        or panel.model != "T2512VBTB"
    ):
        raise RuntimeError("Cần kiểm tra mô hình hoặc bộ chiếu ảnh.")
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("backend", choices=["lmstudio", "ollama", "gguf", "api"])
    smoke(parser.parse_args().backend)
