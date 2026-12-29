"""Chạy từng ảnh độc lập qua Chat.turn, không đưa đáp án, tên tệp hay hãng vào yêu cầu."""

import argparse
import base64
import csv
import hashlib
import io
import json
import time
from pathlib import Path

from PIL import Image, ImageOps

from src.answer import Assistant
from src.chat import Chat
from src.providers import connect


def browser_copy(raw, side):
    # Bản mô phỏng dùng chung để so cùng pixel, kể cả với bản phát hành trước.
    if side:
        with Image.open(io.BytesIO(raw)) as source:
            rgb = ImageOps.exif_transpose(source)
            rgba = rgb.convert("RGBA")
            image = Image.new("RGB", rgba.size, "white")
            image.paste(rgba, mask=rgba.getchannel("A"))
            image.thumbnail((side, side), Image.Resampling.LANCZOS)
            compressed = io.BytesIO()
            image.save(compressed, "JPEG", quality=94)
            return compressed.getvalue()
    return raw


def samples(csv_path):
    root = csv_path.parent.resolve()
    if csv_path.suffix == ".json":
        for row in json.loads(csv_path.read_text("utf8")):
            data = row["image"]
            yield {
                "id": row["key"],
                "file": "public-panels/" + data["name"],
                "sha256": data["sha256"],
            }
        return
    with csv_path.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if not (root / row["file"]).resolve().is_relative_to(root):
                raise ValueError("Đường dẫn ngoài tập thử.")
            yield {k: row[k] for k in ("id", "file", "sha256")}


def run(manifest, out, backend, effort, side):
    selection = list(samples(manifest))
    if len({r["sha256"] for r in selection}) != len(selection):
        raise ValueError("Trùng tệp trong tập kiểm tra.")
    digest = hashlib.sha256(manifest.read_bytes()).hexdigest()
    print("Tổng", len(selection), "ảnh ·", digest, flush=True)
    bot = Chat(Assistant(llm=connect(backend)))
    with out.open("x", encoding="utf8", newline="\n") as fp:
        for i, item in enumerate(selection):
            raw = (manifest.parent / item["file"]).read_bytes()
            if hashlib.sha256(raw).hexdigest() != item["sha256"].lower():
                raise ValueError("Băm ảnh khác bản khóa.")
            picture = browser_copy(raw, side)
            start = time.perf_counter()
            result = bot.turn(
                {
                    "action": "photo",
                    "effort": effort,
                    "image": base64.b64encode(picture).decode(),
                }
            )
            seconds = round(time.perf_counter() - start, 2)
            scan = result.get("reading") or {}
            report = {
                "id": item["id"],
                "sha256": item["sha256"],
                "manifest": digest,
                "input": hashlib.sha256(picture).hexdigest(),
                "side": side,
                "effort": effort,
                "backend": backend,
                "time": seconds,
                "state": result["status"],
                "read": scan.get("status", ""),
                "method": result["method"],
                "scene": scan.get("scene", ""),
                "brand": scan.get("brand", ""),
                "model": scan.get("model", ""),
                "codes": scan.get("codes", []),
                "options": scan.get("options", []),
                "pending": result["status"] == "pending"
                and not result["can_follow"]
                and not result["refs"],
            }
            bot.forget(result["turn"])
            fp.write(json.dumps(report, ensure_ascii=False) + "\n")
            fp.flush()
            print(i + 1, "/", len(selection), seconds, "giây", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument(
        "--backend", choices=("none", "lmstudio", "gguf", "ollama"), default="lmstudio"
    )
    p.add_argument(
        "--effort", choices=("quick", "balanced", "careful"), default="balanced"
    )
    p.add_argument("--side", choices=(0, 1280, 1920), type=int, default=1920)
    run(**vars(p.parse_args()))
