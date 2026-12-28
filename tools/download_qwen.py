"""Tùy chọn riêng cho Windows x64. Kiểm tra SHA-256 trước khi sử dụng."""

import hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
import truststore

FOLDER = Path(__file__).resolve().parents[1] / "work/qwen"
BASE = "https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct-GGUF/resolve/1cd86afb9a95c410a6038ab3b40d8b578c892266/"
FILES = {
    BASE
    + "Qwen3VL-4B-Instruct-Q4_K_M.gguf": "66358cb18bb6b3b1b6675aa412c7a88ef01d228f481184d13668e5201c730a0a",
    BASE
    + "mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf": "30ba2c7dd3127a4561b6cba9d13d0f711c91bdb38742e2f56d73c8cb596bd06d",
}


def fetch(url, progress=None):
    path = FOLDER / url.split("/")[-1]
    if path.is_file():
        with path.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != FILES[url]:
                raise ValueError(path.name)
    else:
        tmp = path.with_suffix(".part")
        print("Đang tải", path.name, flush=True)
        sha = hashlib.sha256()
        with requests.get(url, stream=True, timeout=(20, 600)) as r:
            if r.status_code != 200:
                raise RuntimeError((path.name, r.status_code))
            with tmp.open("wb") as f:
                last = 0
                for block in r.iter_content(1024 * 1024):
                    sha.update(block)
                    f.write(block)
                    if progress and f.tell() // (8 * 1024**2) > last:
                        last = f.tell() // (8 * 1024**2)
                        item = (
                            "bộ chiếu ảnh" if "mmproj" in path.name else "Qwen3-VL-4B"
                        )
                        progress(f"Đang tải {item} · {f.tell() // 1000000} MB")
        if sha.hexdigest() != FILES[url]:
            raise ValueError(path.name)
        tmp.replace(path)
    print("Đã xác thực", path.name, flush=True)


if __name__ == "__main__":
    truststore.inject_into_ssl()
    FOLDER.mkdir(exist_ok=True, parents=True)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(fetch, FILES))
