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


def test_exe_co_ma_nguon_va_bo_chay_dung_phien_ban():
    import io
    import zipfile

    from tools import build_windows as win

    assert allowed("NhaMinh.exe") and not allowed("tools/NhaMinh.exe")
    assert not allowed("Mo_Online.cmd")
    assert allowed("tools/cli/Mo_Online.cmd")
    with pytest.raises(ValueError):
        inspect_blob("NhaMinh.exe", b"MZ\x00\x01")
    with zipfile.ZipFile(io.BytesIO(win.bundle())) as z:
        assert sorted(z.namelist()) == sorted(win.BUNDLE)
        assert all(allowed(name) for name in z.namelist())
        for f in z.namelist():
            assert z.read(f) == win.source_bytes(f)
        assert not any(name.startswith(("work/", "results/")) for name in z.namelist())


def test_du_lieu_doi_thi_phai_dung_lai_exe(monkeypatch):
    from tools import build_windows as win

    mapping = {"src/app.py": b"old"}
    monkeypatch.setattr(win, "BUNDLE", list(mapping))
    monkeypatch.setattr(win, "source_bytes", lambda n: mapping.get(n, b"sample"))
    old = win.source_hashes()
    mapping["src/app.py"] = b"new"
    assert old != win.source_hashes()
