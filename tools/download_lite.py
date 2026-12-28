"""Chỉ tải hai tệp công khai, xác thực TLS và mã băm trước khi sử dụng."""

import hashlib
from pathlib import Path

import requests
import truststore

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "work/lite"
REV = "4de13258303883538bd53b696b452bf8099f0858"
FILES = {
    "tokenizer.json": "6710678b12670bc442b99edc952c4d996ae309a7020c1fa0096dd245c2faf790",
    "onnx/sentence_transformers_quantized.onnx": "f3d37b38cb8d799cd3ff931dcb93282d7a1eedff216a6e88eb0ee95bab5533eb",
}


def digest(p):
    with p.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def main(progress=None):
    truststore.inject_into_ssl()
    FOLDER.mkdir(parents=True, exist_ok=True)
    for path, expected in FILES.items():
        name = FOLDER / Path(path).name
        if name.exists() and digest(name) == expected:
            continue
        url = f"https://huggingface.co/Xenova/bge-m3/resolve/{REV}/{path}"
        tmp = name.with_suffix(".part")
        print("Đang tải", name.name, flush=True)
        with requests.get(url, stream=True, timeout=180) as r:
            if r.status_code != 200:
                raise RuntimeError(f"Lỗi tải tệp {r.status_code}")
            with tmp.open("wb") as f:
                last = 0
                for b in r.iter_content(1024**2):
                    f.write(b)
                    if progress and f.tell() // (8 * 1024**2) > last:
                        last = f.tell() // (8 * 1024**2)
                        progress(
                            f"Đang tải BGE-M3 · {f.tell() // 1000000} MB · {name.name}"
                        )
        if digest(tmp) != expected:
            raise ValueError("Sai mã băm, không nạp trọng số")
        tmp.replace(name)


if __name__ == "__main__":
    main()
