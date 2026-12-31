"""Kiểm tra danh mục, bản khóa và gói ZIP cho nơi nhận. Không tự đăng tải."""

import argparse
import hashlib
import re
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from src.base import ROOT
from src.evaluate import fingerprint
from tools.stage import synthetic_paths

FEATURES = {
    "src/library/scenes.npz": "55de5fe7e79f04c3ee402aec9a0ca3c59ade55a39fcfdde82955541aec7ae7f8",
    "src/library/topics.npz": "d006cb34f5b03125af69963ca16b3de4bd068bbec3b66b3115f130e63e7764ac",
}
FIXED = [
    *FEATURES,
    "datasets/README.md",
    "datasets/canonical_cards_en.jsonl",
    "datasets/dialogue_acts.jsonl",
    "datasets/eval_v3/bilingual_eval_seed.jsonl",
    "datasets/glossary_en_vi.json",
    "datasets/manuals_manifest_en.csv",
    "datasets/safety_en_vi.jsonl",
    "datasets/schema/canonical_manual.schema.json",
    "datasets/schema/dialogue_act.schema.json",
    "datasets/schema/eval_case.schema.json",
    "datasets/schema/safety_sample.schema.json",
    "src/library/extra_manuals.json",
    "src/library/devices.json",
    "src/library/followups.json",
    "src/library/usage.json",
    "desktop/NOTICE-CLIP.txt",
    "docs/appliances.csv",
    "docs/devices-v21.csv",
    ".scratch/trai-nghiem/02-ten-thiet-bi.md",
    "docs/panels.csv",
    "docs/dialogue-challenges.json",
    ".scratch/trai-nghiem/01-hoi-thoai-va-anh.md",
    "requirements-led.txt",
    ".gitattributes",
    ".gitignore",
    "AGENTS.md",
    "agent.md",
    "ASSUMPTIONS.md",
    "ERRORS.md",
    "GLOSSARY.md",
    "PROGRESS.md",
    "README.md",
    "pytest.ini",
    "NhaMinh.exe",
    "desktop/Window.xaml",
    "desktop/Main.cs",
    "desktop/Install.cs",
    "desktop/app.manifest",
    "desktop/checksums.json",
    "desktop/requirements-win64.lock",
    "desktop/requirements-gguf.lock",
    ".scratch/phat-hanh/02-ung-dung-windows.md",
    ".scratch/phat-hanh/03-quet-ma-dien-thoai.md",
    "tools/cli/Cai_BGE.cmd",
    "tools/cli/Dung_Online.cmd",
    "tools/cli/Mo_LM_Studio.cmd",
    "tools/cli/Mo_Ollama.cmd",
    "tools/cli/Mo_Online.cmd",
    "tools/cli/Mo_Qwen.cmd",
    "tools/cli/Mo_So_Tay.cmd",
    "evaluation.lock",
    "requirements.txt",
    "requirements-app.txt",
    "requirements-test.txt",
    "requirements-gguf.txt",
    "requirements-train.txt",
    "data/chunks.jsonl",
    "data/error_codes.csv",
    "data/images.csv",
    "data/manifest.csv",
    "data/questions.csv",
    "data/sources.csv",
    "data/symptoms.csv",
    "src/style.css",
    "src/web/mascot.svg",
    "src/web/logo.svg",
    "src/web/index.html",
    "src/web/chat.css",
    "src/web/chat.js",
    "src/web/invite.html",
    "src/web/invite.css",
    "src/web/invite.js",
    "src/web/guest.js",
    "examples/panel.png",
    "kaggle/data/dataset-metadata.json",
    "kaggle/kernel/kernel-metadata.json",
    "kaggle/kernel/run.ipynb",
    "tools/dashboard.html",
    "tools/install.cmd",
    "tools/start.cmd",
    ".scratch/phat-hanh/01-danh-gia.md",
]
RESULTS = {
    "answers.csv",
    "run.json",
    "environment.json",
    "execution.json",
    "metrics.json",
    "image_answers.csv",
    "finetune.json",
    "report.md",
    "dashboard.html",
    "dev/answers.csv",
    "dev/run.json",
    "dev/metrics.json",
    "dev/demo.json",
    "evidence.json",
}
PATTERNS = [
    r"(?:src|tools)/[a-z_0-9]+\.py",
    r"tests/test_[a-z_0-9]+\.py",
    r"docs/(?:adr/|agents/)?[a-z0-9_-]+\.md",
    r"data/images/panel_(?:0[1-9]|[1-3][0-9]|40)\.jpg",
]
SENSITIVE = re.compile(
    r"(?:github_pat_[A-Za-z0-9_]{28,}|gh[pousr]_[A-Za-z0-9_]{28,}|"
    r"hf_[A-Za-z0-9]{24,}|sk-[A-Za-z0-9_-]{28,}|KGAT_[a-zA-Z0-9_-]{22,}|"
    r"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----|"
    r"https?://[a-z0-9-]+-[0-9]+\.[a-z0-9]+\.devtunnels\.ms|"
    r"https?://[a-z0-9-]+\.trycloudflare\.com(/#\S+)?|"
    r"https?://[^/\s:@]+:[^/\s@]+@|[a-z]:[\\/]Users[\\/][a-z0-9_.-]+[\\/])",
    flags=re.IGNORECASE,
)


def allowed(name):
    return (
        name in FIXED
        or (name.startswith("results/") and name[8:] in RESULTS)
        or any(re.fullmatch(pat, name) for pat in PATTERNS)
    )


def inspect_blob(name, content):
    if not allowed(name):
        raise ValueError(f"Ngoài danh mục phát hành tại {name}")
    if name == "NhaMinh.exe":
        from tools.build_windows import verify_app

        verify_app(content)
        return
    if name in FEATURES:
        if hashlib.sha256(content).hexdigest() != FEATURES[name]:
            raise ValueError("Chỉ cho phép chỉ mục văn bản đã đối chiếu " + name)
        return
    if name.endswith((".jpg", ".png")):
        if not content.startswith((b"\xff\xd8\xff", b"\x89PNG\r\n")):
            raise ValueError(f"Kiểm tra ảnh {name}")
        return
    if SENSITIVE.search(content.decode("utf-8-sig")):
        raise ValueError(f"Kiểm tra nội dung riêng tư trong {name}")


def chosen():
    candidates = [ROOT / p for p in FIXED]
    candidates.extend(synthetic_paths(ROOT / "data"))
    for pattern in (
        "src/*.py",
        "tools/*.py",
        "tests/test_*.py",
        "docs/**/*.md",
        "results/**/*",
    ):
        candidates.extend(p for p in ROOT.glob(pattern) if p.is_file())
    files = {}
    for path in candidates:
        name = path.relative_to(ROOT).as_posix()
        if path.is_symlink() or not path.resolve().is_relative_to(ROOT.resolve()):
            raise ValueError(f"Đường dẫn không hợp lệ tại {name}")
        data = path.read_bytes()
        inspect_blob(name, data)
        files[name] = data
    if fingerprint() != (ROOT / "evaluation.lock").read_text("utf8").strip():
        raise ValueError("Khác bản đánh giá đã khóa.")
    return dict(sorted(files.items()))


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def verify_index(files):
    names = set(git("ls-files", "-z").decode("utf8").strip("\x00").split("\x00"))
    if names != set(files):
        raise ValueError(
            f"Chênh lệch danh mục và Git {sorted(names.symmetric_difference(files))}"
        )
    git("diff", "--exit-code", "--quiet")


def pack(files, path):
    verify_index(files)
    git("diff", "--cached", "--exit-code", "--quiet")
    members = {}
    for name, data in files.items():
        if name.endswith(".cmd"):
            data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        members["rag-thiet-bi/" + name] = data
    with ZipFile(path, "x", compression=ZIP_DEFLATED, compresslevel=8) as z:
        for name, data in members.items():
            z.writestr(name, data)
    with ZipFile(path) as z:
        if set(z.namelist()) != set(members) or any(
            z.read(k) != v for k, v in members.items()
        ):
            raise ValueError("Bản nén không khớp với bản phát hành.")
    print(f"SHA-256 {hashlib.sha256(path.read_bytes()).hexdigest()}")


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--tracked", action="store_true")
    mode.add_argument("--zip", type=Path)
    mode.add_argument("--list", action="store_true")
    options = parser.parse_args()
    files = chosen()
    if options.list:
        print("\n".join(files))
        return
    if options.tracked:
        verify_index(files)
    if options.zip:
        pack(files, options.zip)
    print(
        f"Đã kiểm tra {len(files)} tệp, {sum(map(len, files.values())):,} byte, đúng bản khóa."
    )


if __name__ == "__main__":
    main()
