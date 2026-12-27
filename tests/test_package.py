"""Không phát hành các tệp riêng trên máy hoặc dữ liệu ngoài danh mục."""

import pytest

from tools.package import allowed, inspect_blob


@pytest.mark.parametrize(
    "name",
    [
        ".env",
        "work/online.json",
        "work/qwen/model.gguf",
        "data/images/panel_private.jpg",
        "data/images/panel_41.jpg",
        "data/images/panel_00.jpg",
        "data/source.pdf",
        "kaggle/data/payload.zip",
        "results/evaluation.log",
        "src/access_token",
        "results/checkpoint.jsonl",
        "results/dev/photo.png",
        "../README.md",
        "docs/.env",
        "test/kaggle.json",
    ],
)
def test_khong_mang_di(name):
    assert not allowed(name)


def test_du_tai_nguyen():
    for name in (
        "AGENTS.md",
        "agent.md",
        "data/images/panel_07.jpg",
        "src/web/chat.js",
        "examples/panel.png",
        "results/report.md",
    ):
        assert allowed(name)


def test_loai_tai_khoan_va_dia_chi_tu_file_van_ban():
    for data in (
        "https://" + "test-7861." + "asse.devtunnels.ms/",
        "ghp_" + "x" * 40,
        "-----BEGIN " + "PRIVATE KEY-----",
    ):
        with pytest.raises(ValueError):
            inspect_blob("docs/thu.md", data.encode())
