"""Nội dung các ô Kaggle. Không chạy notebook khi nhập tệp này."""

# %% dữ liệu
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from importlib.metadata import version
from pathlib import Path

split = "__SPLIT__"
digest = "__ARCHIVE_CONTENTS__"
if split not in {"dev", "test"}:
    raise RuntimeError("Đây là mẫu tạo notebook. Chạy tools/stage.py để đóng gói.")
out = Path("/kaggle/working/rag-results")
root = Path("/kaggle/temp/rag-release")
inp = Path("/kaggle/input")
out.mkdir(parents=True, exist_ok=True)
root.mkdir(parents=True, exist_ok=True)
packages = list(inp.rglob("payload.zip"))
if packages:
    with zipfile.ZipFile(packages[0]) as z:
        if any(
            not (root / n).resolve().is_relative_to(root.resolve())
            for n in z.namelist()
        ):
            raise ValueError("Đường dẫn không hợp lệ")
        z.extractall(root)
else:
    base = next(inp.rglob("questions.csv")).parent.parent
    shutil.copytree(base, root, dirs_exist_ok=True)

os.chdir(root)
os.environ.update(
    HF_HOME="/kaggle/temp/hf",
    HF_HUB_DISABLE_XET="1",
    HF_HUB_DOWNLOAD_TIMEOUT="360",
    HF_HUB_ETAG_TIMEOUT="45",
    HF_HUB_DISABLE_PROGRESS_BARS="1",
    HF_HUB_DISABLE_TELEMETRY="1",
    HF_HUB_DISABLE_IMPLICIT_TOKEN="1",
    ANONYMIZED_TELEMETRY="False",
    TOKENIZERS_PARALLELISM="false",
    USE_TF="0",
    USE_FLAX="0",
)
expected = json.loads(digest)
for n, sha in expected.items():
    buf = Path(n).read_bytes()
    if n.endswith((".py", ".csv", ".jsonl", ".json", ".lock")):
        buf = buf.replace(b"\r\n", b"\n")
    if hashlib.sha256(buf).hexdigest() != sha:
        raise ValueError(f"Kiểm tra lại phiên bản dataset ở tệp {n}")
print("Đã kiểm chứng", len(expected), "tệp. Tập", split)
gpu = subprocess.check_output(
    ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv"], text=True
)
print(gpu)
print("Python", sys.version, "Torch", version("torch"))

# %% môi trường
# Giữ bộ PyTorch, CUDA do Kaggle cấp. Chạy đánh giá ở tiến trình mới.
deps = [
    "transformers==4.57.6",
    "sentence-transformers==5.2.2",
    "accelerate==1.12.0",
    "rank-bm25==0.2.2",
    "chromadb==1.5.9",
    "huggingface-hub==0.36.2",
    "tokenizers==0.22.2",
]
subprocess.run(
    [
        sys.executable,
        "-m",
        "pip",
        "install",
        "-q",
        "--disable-pip-version-check",
        *deps,
    ],
    check=True,
)
libs = [
    "torch",
    "torchvision",
    "transformers",
    "sentence-transformers",
    "rank-bm25",
    "chromadb",
    "accelerate",
    "huggingface-hub",
    "tokenizers",
    "numpy",
    "Pillow",
]
env = {lib: version(lib) for lib in libs}
env.update(python=sys.version.split()[0], gpu=gpu.strip())
(out / "environment.json").write_text(json.dumps(env, indent=2), encoding="utf8")
print(env)

# %% phép đo
# Một lần đánh giá hoàn tất chỉ được đọc lại. Phiên dở tiếp tục theo checkpoint.
for name in ("run.json", "checkpoint.jsonl"):
    recovered = Path("resume") / name
    if recovered.exists() and not (out / name).exists():
        shutil.copyfile(recovered, out / name)


def experiment(phase, folder):
    folder.mkdir(exist_ok=True, parents=True)
    report = folder / "metrics.json"
    if report.exists():
        m = json.loads(report.read_text("utf8"))
        if m["split"] != phase or (
            Path("evaluation.lock").exists()
            and m["sha256"] != Path("evaluation.lock").read_text().strip()
        ):
            raise ValueError("Có dữ liệu từ lần đánh giá khác")
        print("Đọc lại kết quả", phase)
        return m

    command = [
        sys.executable,
        "-u",
        "-m",
        "src.evaluate",
        "--mode",
        "bge",
        "--backend",
        "qwen",
        "--split",
        phase,
        "--out",
        str(folder),
        "--resume",
    ]
    if phase == "test":
        command.append("--images")
    with (folder / "evaluation.log").open("a", encoding="utf8") as log:
        proc = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
        )
        for line in proc.stdout:
            clean = re.sub(r"https?://\S+", "[đường dẫn]", line)
            clean = re.sub(r"(?i)(Bearer|token|key)[ :=]+\S+", r"\1 [ẩn]", clean)
            log.write(clean)
            log.flush()
            if not clean.startswith(" ") and clean.strip():
                print(clean[:320].rstrip(), flush=True)
        status = proc.wait()
    if status or not report.exists():
        print("LỖI ở tập", phase, "mã thoát", status, flush=True)
        print((folder / "evaluation.log").read_text(encoding="utf8")[-3200:])
        return None
    return json.loads(report.read_text("utf8"))


dev = experiment("dev", out / "dev" if split == "test" else out)
metrics = None
if dev:
    print("Kết quả dev", dev["results"]["D"], flush=True)
    if split == "dev":
        metrics = dev
    elif dev["sha256"] != Path("evaluation.lock").read_text().strip():
        print("Chưa đúng phiên bản khóa. Không chấm test.")
    elif dev["results"]["D"]["symptom_hit3"] < 0.90:
        print("Cần đánh giá khả năng tinh chỉnh embedding trước khi chấm test.")
    else:
        metrics = experiment("test", out)

status = "COMPLETE" if metrics else "INCOMPLETE"
summary = {
    "status": status,
    "split": split,
    "checks": metrics["checks"] if metrics else {},
}
(out / "execution.json").write_text(json.dumps(summary, indent=2), encoding="utf8")
# Chỉ đóng gói kết quả từ chính phép đo này, tránh mọi tệp cấu hình tài khoản.
names = [
    "run.json",
    "answers.csv",
    "image_answers.csv",
    "checkpoint.jsonl",
    "metrics.json",
    "environment.json",
    "demo.json",
    "evaluation.log",
    "execution.json",
]
archive = out.parent / ("rag-evidence-" + split + ".zip")
with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as z:
    for prefix in ("", "dev/"):
        for name in names:
            f = out / prefix / name
            if f.is_file():
                z.write(f, prefix + name)

print(
    summary, archive.name, hashlib.sha256(archive.read_bytes()).hexdigest(), flush=True
)
if metrics:
    print(json.dumps(metrics, indent=2, ensure_ascii=False))
else:
    print("INCOMPLETE. Kiểm tra log, lấy bản lưu và chỉ tiếp tục các mục còn thiếu.")
