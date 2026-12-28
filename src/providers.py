"""Nối một máy chủ mô hình cho mỗi tiến trình web, trước khi nhận yêu cầu."""

import os
import re

import requests

from .llm import LLM

NAMES = {
    "none": "OCR cục bộ",
    "lmstudio": "LM Studio",
    "ollama": "Ollama",
    "qwen": "Qwen3-VL · FP16",
    "gguf": "Qwen3-VL · Q4",
    "api": "API riêng",
}


LOCAL = {"lmstudio": ("LM Studio", 1234), "ollama": ("Ollama", 11434)}
MODEL_ID = "so-tay-qwen3-vl-4b"


def compatible_qwen(name):
    name = name.lower()
    return "qwen3vl4b" in re.sub(r"[^a-z0-9]", "", name) and all(
        part not in name for part in ("thinking", "mmproj", "cloud")
    )


def choose_model(provider, models, requested):
    models = [
        m for m in models if isinstance(m, str) and m and "cloud" not in m.lower()
    ]
    if requested:
        if requested in models:
            return requested
        raise RuntimeError("Không thấy RAG_MODEL trong danh sách mô hình cục bộ.")
    if provider == "ollama":
        if "qwen3-vl:4b" in models:
            return "qwen3-vl:4b"
        raise RuntimeError("Chưa thấy mô hình. Hãy chạy ollama pull qwen3-vl:4b.")
    if MODEL_ID in models:
        return MODEL_ID
    possible = [m for m in models if compatible_qwen(m)]
    if len(possible) == 1:
        return possible[0]
    raise RuntimeError(
        "Hãy nạp Qwen3-VL-4B-Instruct trong LM Studio. Nếu có nhiều bản, đặt RAG_MODEL theo tên API."
    )


def connect(backend):
    if backend == "none":
        return None
    if backend not in LOCAL:
        return LLM(backend)
    name, default = LOCAL[backend]
    try:
        port = int(os.getenv("RAG_PROVIDER_PORT", str(default)))
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        raise ValueError("Cổng mô hình phải là số nguyên từ 1 đến 65535.") from None
    url = f"http://127.0.0.1:{port}/v1"
    key = os.getenv("LM_API_TOKEN") if backend == "lmstudio" else None
    headers = {"Authorization": "Bearer " + key} if key else {}
    try:
        with requests.Session() as probe:
            probe.trust_env = False
            response = probe.get(
                url + "/models", headers=headers, timeout=(3, 10), allow_redirects=False
            )
        if response.status_code in (401, 403):
            raise RuntimeError(
                f"{name} yêu cầu xác thực. Kiểm tra quyền truy cập máy chủ."
            )
        if response.status_code != 200:
            raise RuntimeError(
                f"{name} trả HTTP {response.status_code} khi đọc danh sách mô hình."
            )
        obj = response.json()
        models = [m.get("id") for m in obj["data"] if isinstance(m, dict)]
    except (requests.RequestException, KeyError, TypeError, ValueError):
        raise RuntimeError(
            f"Không kết nối được {name} tại {url}. Kiểm tra máy chủ và cổng rồi mở lại."
        ) from None
    model = choose_model(backend, models, os.getenv("RAG_MODEL"))
    # Bỏ cấu hình của API bên ngoài và bỏ qua proxy hệ thống trên loopback.
    os.environ.update(RAG_API_URL=url, RAG_MODEL=model)
    for field in ["NO_PROXY", "no_proxy"]:
        current = os.environ.get(field, "")
        os.environ[field] = ",".join(
            filter(None, [current, "localhost", "127.0.0.1", "::1"])
        )
    if key:
        os.environ["RAG_API_KEY"] = key
    else:
        os.environ.pop("RAG_API_KEY", None)
    return LLM("api")
