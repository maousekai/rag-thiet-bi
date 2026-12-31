"""Dựng ứng dụng WPF bằng .NET Framework, có Python 3.12 nhúng, không cần quyền quản trị."""

import argparse
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "desktop"
BUILD = ROOT / "work/win-build"
SDK = Path(os.getenv("WINDIR", r"C:\Windows")) / "Microsoft.NET/Framework64/v4.0.30319"
PY_ZIP = "python-3.12.10-embed-amd64.zip"
PY_URL = "https://www.python.org/ftp/python/3.12.10/" + PY_ZIP
PY_SHA = "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3"
PIP_NAME = "pip-25.0.1-py3-none-any.whl"
PIP_SHA = "c46efd13b6aa8279f33f2864459c8ce587ea6a1a59ee20de055868d8f7688f7f"
PIP_URL = "https://pypi.org/pypi/pip/25.0.1/json"
VISION = {
    "segments.onnx": "2003e15e60e9cb06c6a246e37e5211406e32a12cd1e9ff835b96a75b544a74f8",
    "appliance.npz": "61d3f6d4ddfbf15ced3710470ca3d71425c9c8bfd44d46777f3fd4bb73d90270",
    "vision_model_quantized.onnx": "583fd1110a514667812fee7d684952aaf82a99b959760c8d7dca7e0ab9839299",
}
BUNDLE = [
    *[
        "src/" + f + ".py"
        for f in (
            "__init__",
            "app",
            "answer",
            "base",
            "chat",
            "bilingual_cards",
            "bilingual_nlu",
            "safety_bilingual",
            "advice",
            "catalog",
            "dialogue",
            "guides",
            "usage_intent",
            "semantic",
            "eyes",
            "scene",
            "led",
            "index",
            "interaction",
            "llm",
            "panel",
            "products",
            "providers",
            "retrieve",
            "vision",
        )
    ],
    *[
        "tools/" + f + ".py"
        for f in (
            "__init__",
            "desktop",
            "guest",
            "share",
            "process",
            "check_web",
            "lmstudio",
            "online",
            "download_lite",
            "download_scene",
            "download_qwen",
        )
    ],
    *[
        "data/" + f
        for f in (
            "manifest.csv",
            "error_codes.csv",
            "sources.csv",
            "symptoms.csv",
            "chunks.jsonl",
        )
    ],
    *[
        "src/web/" + f
        for f in (
            "logo.svg",
            "mascot.svg",
            "chat.css",
            "chat.js",
            "index.html",
            "invite.html",
            "invite.css",
            "invite.js",
            "guest.js",
        )
    ],
    "datasets/canonical_cards_en.jsonl",
    "datasets/glossary_en_vi.json",
    "src/library/extra_manuals.json",
    "src/library/devices.json",
    "src/library/usage.json",
    "src/library/followups.json",
    "src/library/scenes.npz",
    "src/library/topics.npz",
    "desktop/NOTICE-CLIP.txt",
    "examples/panel.png",
    "desktop/requirements-win64.lock",
    "desktop/requirements-gguf.lock",
]


def checked_resource(name, url, digest):
    dest = BUILD / name
    if not dest.exists():
        import requests
        import truststore

        truststore.inject_into_ssl()
        if name == PIP_NAME:
            source = Path(sys.base_prefix) / "Lib/ensurepip/_bundled" / name
            if (
                source.is_file()
                and hashlib.sha256(source.read_bytes()).hexdigest() == digest
            ):
                shutil.copyfile(source, dest)
            else:
                response = requests.get(url, timeout=30)
                response.raise_for_status()
                url = next(
                    r["url"] for r in response.json()["urls"] if r["filename"] == name
                )
        if not dest.exists():
            r = requests.get(url, timeout=(20, 180))
            r.raise_for_status()
            if hashlib.sha256(r.content).hexdigest() != digest:
                raise ValueError("Mã băm tải về không đúng cho " + name)
            dest.write_bytes(r.content)
    if hashlib.sha256(dest.read_bytes()).hexdigest() != digest:
        raise ValueError("Sai mã băm " + name)
    return dest


def source_bytes(name):
    data = (ROOT / name).read_bytes()
    if name.endswith((".png", ".npz")):
        return data
    return data.replace(b"\r\n", b"\n")


def bundle():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name in sorted(BUNDLE):
            info = zipfile.ZipInfo(name)
            info.create_system = 0
            z.writestr(
                info,
                source_bytes(name),
                compress_type=zipfile.ZIP_DEFLATED,
                compresslevel=8,
            )
    return buf.getvalue()


def runtime_id():
    h = hashlib.sha256((PY_SHA + PIP_SHA).encode("ascii"))
    for f in BUNDLE:
        if f.endswith(".lock"):
            h.update(source_bytes(f))
    return h.hexdigest().encode("ascii")


WINDOWS_FILES = [
    "desktop/Install.cs",
    "desktop/Main.cs",
    "desktop/app.manifest",
    "desktop/Window.xaml",
    "tools/build_windows.py",
]
CHECKSUMS = FOLDER / "checksums.json"


def source_hashes():
    return {
        f: hashlib.sha256(source_bytes(f)).hexdigest()
        for f in sorted(BUNDLE + WINDOWS_FILES)
    }


def receipt(blob):
    return {
        "exe_sha256": hashlib.sha256(blob).hexdigest(),
        "python_sha256": PY_SHA,
        "pip_sha256": PIP_SHA,
        "sources_sha256": source_hashes(),
    }


def verify_app(content):
    if len(content) < 10000000 or content[:2] != b"MZ":
        raise ValueError("Tệp ứng dụng không hợp lệ.")
    if not CHECKSUMS.is_file() or json.loads(CHECKSUMS.read_text("utf8")) != receipt(
        content
    ):
        raise ValueError(
            "Mã nguồn và ứng dụng khác bản. Chạy python -m tools.build_windows trước khi đóng gói."
        )


def icons():
    import resvg_py
    from PIL import Image

    for name, scale in [("mascot", 3), ("logo", 8)]:
        svg = (ROOT / "src/web" / (name + ".svg")).read_text("utf8")
        pixels = resvg_py.svg_to_bytes(
            svg_string=svg, zoom=scale, skip_system_fonts=True
        )
        (BUILD / (name + ".png")).write_bytes(pixels)
    with Image.open(BUILD / "logo.png") as im:
        im.save(
            BUILD / "NhaMinh.ico",
            sizes=[(s, s) for s in (16, 24, 32, 48, 64, 96, 128, 256)],
        )


def vision_files():
    result = {}
    for name, digest in VISION.items():
        source = ROOT / "work/scene" / name
        if (
            not source.is_file()
            or source.is_symlink()
            or hashlib.sha256(source.read_bytes()).hexdigest() != digest
        ):
            raise ValueError("Thiếu hoặc sai tệp mô hình đã kiểm tra " + name)
        result[name] = source
    manifest = BUILD / "vision.id"
    manifest.write_text(json.dumps(VISION, sort_keys=True), encoding="ascii")
    result["vision.id"] = manifest
    return result


def build(target, vision=False):
    if vision and target.resolve() == (ROOT / "NhaMinh.exe").resolve():
        raise ValueError("Đặt bản có trọng số ở ngoài kho mã bằng --out.")
    BUILD.mkdir(parents=True, exist_ok=True)
    icons()
    runtime = checked_resource(PY_ZIP, PY_URL, PY_SHA)
    pip = checked_resource(PIP_NAME, PIP_URL, PIP_SHA)
    (BUILD / "source.zip").write_bytes(bundle())
    (BUILD / "runtime.id").write_bytes(runtime_id())
    refs = [
        "System.dll",
        "System.Core.dll",
        "System.Xaml.dll",
        "System.Web.Extensions.dll",
        "System.IO.Compression.dll",
        "WPF/WindowsBase.dll",
        "WPF/PresentationCore.dll",
        "WPF/PresentationFramework.dll",
    ]
    resources = {
        "python.zip": runtime,
        "pip.whl": pip,
        "source.zip": BUILD / "source.zip",
        "logo.png": BUILD / "logo.png",
        "mascot.png": BUILD / "mascot.png",
        "runtime.id": BUILD / "runtime.id",
        "window.xaml": FOLDER / "Window.xaml",
    }
    if vision:
        resources.update(vision_files())
    exe = BUILD / ("NhaMinh-Vision.exe" if vision else "NhaMinh.exe")
    command = [
        str(SDK / "csc.exe"),
        "/nologo",
        "/target:winexe",
        "/platform:x64",
        "/optimize+",
        "/codepage:65001",
        "/out:" + str(exe),
        "/win32icon:" + str(BUILD / "NhaMinh.ico"),
        "/win32manifest:" + str(FOLDER / "app.manifest"),
        *["/r:" + str(SDK / r) for r in refs],
        *["/resource:" + str(v) + "," + k for k, v in resources.items()],
        str(FOLDER / "Install.cs"),
        str(FOLDER / "Main.cs"),
    ]
    subprocess.run(command, check=True, cwd=BUILD)
    blob = exe.read_bytes()
    for key, resource in resources.items():
        if resource.read_bytes() not in blob:
            raise ValueError(f"Ứng dụng thiếu tài nguyên {key}")
    if target.resolve() != exe.resolve():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(exe, target)
    if target.resolve() == (ROOT / "NhaMinh.exe").resolve():
        CHECKSUMS.write_text(
            json.dumps(receipt(blob), indent=2, sort_keys=True) + "\n",
            encoding="utf8",
            newline="\n",
        )
        verify_app(target.read_bytes())
    print(f"{target.name} · {target.stat().st_size:,} byte · {len(BUNDLE)} tệp chạy")
    print(hashlib.sha256(target.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=ROOT / "NhaMinh.exe")
    parser.add_argument(
        "--vision",
        action="store_true",
        help="Thêm bộ nhận ảnh vào EXE riêng, ngoài gói nộp",
    )
    args = parser.parse_args()
    build(args.out, args.vision)
