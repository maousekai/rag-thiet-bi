"""Tải riêng bộ nhìn toàn cảnh, chỉ từ bản công khai đã đối chiếu."""

import argparse
import tempfile
from pathlib import Path

import requests
import truststore

from src.scene import WEIGHTS, verified

REVISION = "6b7c523703ae26e39be4b03774966f8571c7f523"
URL = f"https://huggingface.co/Xenova/clip-vit-base-patch32/resolve/{REVISION}/onnx/vision_model_quantized.onnx"


def prepare(progress=None):
    if verified():
        return
    truststore.inject_into_ssl()
    WEIGHTS.parent.mkdir(parents=True, exist_ok=True)
    if progress:
        progress("Đang tải bộ nhận diện toàn máy, khoảng 89 MB…")
    with tempfile.TemporaryDirectory(dir=WEIGHTS.parent) as tmp:
        part = Path(tmp) / "vision.part"
        with requests.get(URL, stream=True, timeout=(12, 120)) as r:
            r.raise_for_status()
            with part.open("wb") as handle:
                for i, chunk in enumerate(r.iter_content(1024**2)):
                    handle.write(chunk)
                    if handle.tell() > 89117001:
                        raise ValueError("Tệp nhìn toàn cảnh không đúng dung lượng.")
                    if progress and i % 8 == 7:
                        progress(
                            f"Đang tải bộ nhận diện toàn máy · {handle.tell() // 1000000}/89 MB"
                        )
        if not verified(part):
            raise ValueError("Bản nhận diện toàn máy không đúng mã băm.")
        part.replace(WEIGHTS)


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    prepare(print)
