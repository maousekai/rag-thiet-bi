"""Đóng gói theo danh sách cho phép. Không tự gửi dữ liệu."""

import argparse
import csv
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DS = "rag-thiet-bi-vn"
KERNEL = "rag-thiet-bi-vn-qwen"


def synthetic_paths(folder):
    with (folder / "images.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    listed = {r["file"] for r in rows if r.get("synthetic") == "1"}
    expected = {f"images/panel_{n:02}.jpg" for n in range(1, 41)}
    if listed != expected or len(rows) != 40:
        raise ValueError("Danh mục phải có đúng 40 ảnh tổng hợp của dự án.")
    result = [folder / f for f in sorted(expected)]
    if any(
        not f.is_file()
        or f.is_symlink()
        or not f.resolve().is_relative_to(folder.resolve())
        for f in result
    ):
        raise ValueError("Tệp ảnh không thuộc thư mục dữ liệu.")
    return result


def stage(owner, split, dest, resume_from=None):
    if split not in {"test", "dev"} or (resume_from and split != "test"):
        raise ValueError("Chỉ dùng lại checkpoint trên cùng lượt test")

    data = dest / "data"
    kernel = dest / "kernel"
    for folder, allowed in (
        (data, {"payload.zip", "dataset-metadata.json"}),
        (kernel, {"kernel-metadata.json", "run.ipynb"}),
    ):
        folder.mkdir(exist_ok=True, parents=True)
        if (
            folder.is_symlink()
            or folder.is_junction()
            or any(
                not f.is_file() or f.is_symlink() or f.name not in allowed
                for f in folder.iterdir()
            )
        ):
            raise ValueError(
                "Hãy dùng thư mục đích riêng, không kèm tệp ngoài danh sách."
            )

    def write(path, obj):
        path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), "utf-8")

    write(
        data / "dataset-metadata.json",
        {
            "title": "RAG thiet bi VN",
            "id": owner + "/" + DS,
            "licenses": [{"name": "other"}],
            "isPrivate": True,
            "description": "Bộ đánh giá riêng tư gồm mã nguồn, dữ liệu tiếng Việt đã xử lý và ảnh tổng hợp. Không có PDF hoặc thông tin đăng nhập.",
        },
    )
    write(
        kernel / "kernel-metadata.json",
        {
            "id": owner + "/" + KERNEL,
            "title": "RAG thiet bi VN Qwen",
            "code_file": "run.ipynb",
            "language": "python",
            "kernel_type": "notebook",
            "is_private": True,
            "enable_gpu": True,
            "enable_internet": True,
            "dataset_sources": [owner + "/" + DS],
            "competition_sources": [],
            "kernel_sources": [],
            "model_sources": [],
        },
    )
    files = [
        ROOT / "src" / n
        for n in [
            "__init__.py",
            "base.py",
            "index.py",
            "retrieve.py",
            "answer.py",
            "llm.py",
            "vision.py",
            "evaluate.py",
        ]
    ]
    files += [
        ROOT / "data" / n
        for n in [
            "manifest.csv",
            "error_codes.csv",
            "sources.csv",
            "symptoms.csv",
            "questions.csv",
            "images.csv",
            "chunks.jsonl",
        ]
    ]
    files += synthetic_paths(ROOT / "data")
    if split == "test":
        files.append(ROOT / "evaluation.lock")
    files.append(ROOT / "examples/panel.png")
    payload = {f.relative_to(ROOT).as_posix(): f for f in files}
    if resume_from:
        config = json.loads((resume_from / "run.json").read_text("utf8"))
        expected = {
            "split": "test",
            "mode": "bge",
            "backend": "qwen",
            "variants": "ABCD",
            "images": True,
            "sha256": (ROOT / "evaluation.lock").read_text("utf8").strip(),
        }
        if config != expected or (resume_from / "metrics.json").exists():
            raise ValueError(
                "Chỉ được tiếp tục bảng đang dở với cùng mô hình, cấu hình và mã băm."
            )
        for name in ["run.json", "checkpoint.jsonl"]:
            payload["resume/" + name] = resume_from / name

    hashes = {}
    with zipfile.ZipFile(
        data / "payload.zip", "w", compression=zipfile.ZIP_DEFLATED
    ) as z:
        for name, path in payload.items():
            buf = path.read_bytes()
            if path.suffix in (".csv", ".py", ".json", ".jsonl", ".lock"):
                buf = buf.replace(b"\r\n", b"\n")
            hashes[name] = hashlib.sha256(buf).hexdigest()
            z.writestr(name, buf)
    code = (ROOT / "tools/kaggle_boot.py").read_text("utf8")
    code = code.replace("__SPLIT__", split).replace(
        '"__ARCHIVE_CONTENTS__"', repr(json.dumps(hashes, separators=(",", ":")))
    )
    # Cùng một chương trình cho notebook và phiên tương tác trên Kaggle.
    with zipfile.ZipFile(
        data / "payload.zip", "a", compression=zipfile.ZIP_DEFLATED
    ) as archive:
        archive.writestr("src/run_kaggle.py", code.encode("utf8"))
    cells = []

    def add(kind, source):
        item = {
            "id": f"rag-{len(cells)}",
            "cell_type": kind,
            "metadata": {},
            "source": source.strip().splitlines(keepends=True),
        }
        if kind == "code":
            compile(source.strip(), "run.ipynb", "exec")
            item.update(execution_count=None, outputs=[])
        cells.append(item)

    add(
        "markdown",
        f"# Tra cứu thiết bị gia dụng · BGE-M3 và Qwen3-VL\nTập **{split}** · Dữ liệu riêng tư. Cần GPU T4 và Internet. Kiểm tra mã băm trước khi chạy. Khi chấm test, chạy dev trước và chỉ tiếp tục nếu đạt điều kiện về Hit@3 triệu chứng. Đầu ra A–C chỉ để nghiên cứu và có thể sai. Nếu xuất hiện INCOMPLETE, xem nhật ký và tiếp tục từ bản lưu, tránh chạy lại các câu đã chấm.",
    )
    for block in code.split("# %% ")[1:]:
        add("code", block.split("\n", 1)[1])
    notebook = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            }
        },
        "cells": cells,
    }
    write(kernel / "run.ipynb", notebook)
    print(f"{len(payload) + 1} tệp · {split} · {data} · {kernel}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("owner")
    parser.add_argument("--split", choices=["test", "dev"], default="dev")
    parser.add_argument("--dest", type=Path, default=ROOT / "work/kaggle")
    parser.add_argument("--resume-from", type=Path)
    stage(**vars(parser.parse_args()))
