"""Nhận một lần đo hoàn chỉnh, giữ tách biệt tệp đo gốc và báo cáo công bố."""

import argparse
import hashlib
import json
import shutil
import tempfile
import zipfile
from pathlib import Path

from src.base import ROOT
from src.finetune import eligible, run
from tools import dashboard, report
from tools.package import inspect_blob
from tools.validate_results import checked, verify

RAW = {
    "run.json",
    "answers.csv",
    "image_answers.csv",
    "metrics.json",
    "environment.json",
    "execution.json",
    "dev/run.json",
    "dev/answers.csv",
    "dev/metrics.json",
    "dev/demo.json",
}
ARCHIVE = RAW | {
    "evaluation.log",
    "dev/evaluation.log",
    "checkpoint.jsonl",
    "dev/checkpoint.jsonl",
}


def read_zip(path):
    files = {}
    with zipfile.ZipFile(path) as archive:
        for entry in archive.infolist():
            name = entry.filename
            checked(
                name in ARCHIVE
                and name not in files
                and entry.file_size <= 16 * 1024 * 1024,
                "danh mục bằng chứng",
            )
            # Không trích xuất đường dẫn qua tên do tệp nén cung cấp.
            if name.endswith(".log"):
                files[name] = b""
            else:
                files[name] = archive.read(entry)
    return files


def extract_data(files, dest):
    state = json.loads(files.get("execution.json", b"{}"))
    checked(
        state.get("status") == "COMPLETE" and state.get("split") == "test",
        "lượt đo hoặc INCOMPLETE",
    )
    checked(RAW.issubset(files), "thiếu tệp đo")
    if dest.exists() and any(dest.iterdir()):
        raise ValueError("Thư mục kết quả phải trống.")
    for name in sorted(RAW):
        inspect_blob("results/" + name, files[name])
        file = dest / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(files[name])
    return state


def check_records(buf, rows, images):
    remaining = {f"{r['variant']}-{r['id']}": r for r in rows}
    remaining.update({x["file"]: x for x in images})
    for line in buf.decode("utf8").splitlines():
        key, row = json.loads(line)
        checked(key in remaining, "bản lưu lặp hoặc sai mã")
        checked(
            {k: str(v) for k, v in row.items()} == remaining.pop(key),
            "nội dung bản lưu " + key,
        )
    checked(not remaining, "bản lưu chưa đầy đủ")


def digest(b):
    return hashlib.sha256(b).hexdigest()


def proof(files, folder, archive_hash):
    state = extract_data(files, folder)
    for prefix, split in (("dev/", "dev"), ("", "test")):
        m, rows, images = verify(folder / prefix)
        checked(
            (m["split"], m["mode"], m["backend"], m["variants"], m["images"])
            == (split, "bge", "qwen", "ABCD", split == "test"),
            "cấu hình GPU",
        )
        checked(len(rows) == (120 if split == "dev" else 280), "số lượt")
        checked(len(images) == (0 if split == "dev" else 40), "số ảnh")
        check_records(files[prefix + "checkpoint.jsonl"], rows, images)
        if split == "test":
            checked(m["checks"] == state["checks"], "ngưỡng trên máy chạy")
        else:
            checked(
                not eligible(m) and m["results"]["D"]["symptom_hit3"] >= 0.9,
                "điều kiện tinh chỉnh",
            )
            ft = run(m, folder / "training")
            ft["reason"] = (
                "Không tinh chỉnh vì Hit@3 nhóm triệu chứng trên tập phát triển đã đạt ngưỡng 90%."
            )
            write_json(folder / "finetune.json", ft)
    manifest = {
        "archive_sha256": archive_hash,
        "original_sha256": {
            k: digest(files[k].replace(b"\r\n", b"\n")) for k in sorted(RAW)
        },
        "normalized": "LF",
        "checkpoint_ok": True,
        "note": "metrics.json được bổ sung trường audit sau khi kiểm chứng. Mã băm gốc dùng bản trước bước này.",
    }
    write_json(folder / "evidence.json", manifest)
    report.build(folder)
    dashboard.build(folder)
    verify_published(folder)


def write_json(path, obj):
    path.write_text(
        json.dumps(obj, indent=2, ensure_ascii=False) + "\n",
        encoding="utf8",
        newline="\n",
    )


def verify_published(folder):
    """Kiểm lại bản công bố từ CSV và trường audit, không khởi động mô hình."""
    evidence = json.loads((folder / "evidence.json").read_text("utf8"))
    m, rows, images = verify(folder)
    dev, _, _ = verify(folder / "dev")
    for k in RAW:
        buf = (folder / k).read_bytes()
        if k == "metrics.json":
            buf = json.dumps(
                {key: v for key, v in m.items() if key != "audit"},
                indent=2,
                ensure_ascii=False,
            ).encode("utf8")
        checked(
            digest(buf.replace(b"\r\n", b"\n")) == evidence["original_sha256"][k],
            "mã băm " + k,
        )
    ft = json.loads((folder / "finetune.json").read_text("utf8"))
    env = json.loads((folder / "environment.json").read_text("utf8"))
    checked(
        m["audit"] == report.values(m, rows, images, dev, ft, env),
        "bảng đếm và phân nhóm",
    )
    checked(
        (folder / "report.md").read_text("utf8") == report.markdown(m, rows, images),
        "báo cáo Markdown",
    )
    checked(
        (folder / "dashboard.html").read_text("utf8")
        == dashboard.render(m, rows, images),
        "báo cáo HTML",
    )
    print("Đã đối soát bằng chứng, CSV, JSON, Markdown và HTML.")


def publish(path, dest):
    if dest.exists() and any(dest.iterdir()):
        raise ValueError("Vui lòng chọn đích mới để không ghi đè kết quả.")
    files = read_zip(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as td:
        folder = Path(td)
        proof(files, folder, digest(path.read_bytes()))
        shutil.copytree(folder, dest, dirs_exist_ok=True)
    verify_published(dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path, nargs="?")
    parser.add_argument("--dest", type=Path, default=ROOT / "results")
    opts = parser.parse_args()
    if opts.archive:
        publish(opts.archive, opts.dest)
    else:
        verify_published(opts.dest)
