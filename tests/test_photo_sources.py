"""Kiểm tra nguồn và chế độ ngoại tuyến, không dùng ảnh thật hay mạng."""

import io
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

import pytest
from PIL import Image

from tools import prepare_appliances as photos
from tools import prepare_panels as panels


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def blocked(*args, **kwargs):
        pytest.fail("Kiểm thử không được kết nối mạng")

    monkeypatch.setattr("requests.sessions.Session.request", blocked)
    monkeypatch.setattr("truststore.inject_into_ssl", lambda: None)


@pytest.mark.parametrize(
    "source, counts, credits",
    [
        (
            photos.APPLIANCES,
            {
                "washer_front": 36,
                "washer_top": 27,
                "ac_wall": 31,
                "ac_remote": 10,
                "other": 16,
            },
            "ghi-cong-anh.md",
        ),
        (
            panels.PANELS,
            {
                "washer_panel": 19,
                "ac_panel": 18,
                "ac_remote": 4,
                "appliance_label": 3,
                "other": 16,
            },
            "ghi-cong-can-canh.md",
        ),
    ],
)
def test_approved_sources_and_credit(source, counts, credits):
    _, rows = photos.load_catalog(source, source.manifest)
    assert Counter(r["label"] for r in rows) == counts
    lines = (source.manifest.parent / credits).read_text(encoding="utf-8").splitlines()
    for row in rows:
        name = Path(row["file"]).name
        (entry,) = [line for line in lines if name in line]
        assert unquote(row["source_url"]) in unquote(entry)
        assert row["license_url"] in entry
        assert row["attribution"] in entry
        assert row["copyright_notice"] in entry


def test_groups_and_cross_set_duplicates():
    rows = panels.catalog(panels.PANELS.manifest)
    whole = photos.APPLIANCES.manifest
    panels.compare_whole(rows, whole)
    group = {
        r.get("related_appliance_ref") or r["ref"] for r in photos.catalog(whole) + rows
    }
    assert len(group) == 176
    assert sum(bool(r["crop_xyxy"]) for r in rows) == 3
    with pytest.raises(ValueError, match="trùng"):
        panels.compare_whole(
            [dict(rows[0], sha256=photos.catalog(whole)[0]["sha256"])], whole
        )
    with pytest.raises(ValueError, match="tham chiếu"):
        panels.compare_whole([dict(rows[0], related_appliance_ref="M0-999")], whole)


@pytest.mark.parametrize(
    "tool,source", [(photos, photos.APPLIANCES), (panels, panels.PANELS)]
)
def test_cli_defaults_offline_even_if_missing(tool, source, tmp_path, monkeypatch):
    # Danh mục giữ nguyên nội dung với xuống dòng LF. Thư mục chạy không phải gốc dự án.
    data = source.manifest.read_bytes().replace(b"\r\n", b"\n")
    monkeypatch.setattr(photos, "ROOT", tmp_path.resolve())
    source.manifest.parent.mkdir()
    source.manifest.write_bytes(data)
    monkeypatch.chdir(source.manifest.parent)
    with pytest.raises(ValueError, match="Thiếu ảnh"):
        tool.main([])
    assert not source.root.exists()
    source.manifest.write_bytes(data + b"\n")
    with pytest.raises(ValueError, match="khác bản đã duyệt"):
        tool.main(["--fetch"])
    assert not source.root.exists()


def synthetic_photo(crop=False):
    image = Image.new("RGB", (32, 24), "teal")
    image.paste("white", (9, 7, 16, 20))
    stream = io.BytesIO()
    image.save(stream, format="JPEG")
    clean = stream.getvalue()
    raw = clean[:2] + b"\xff\xff\xfe\x00\x05ghi" + clean[2:]
    row = {
        "file": "images/wm1.jpg",
        "ref": "M1-1",
        "label": "other",
        "provider": "Wikimedia Commons",
        "download_sha256": photos.sha256(raw),
    }
    if crop:
        row["crop_xyxy"] = "4 2 29 22"
        output = io.BytesIO()
        with Image.open(io.BytesIO(clean)) as im:
            im.crop((4, 2, 29, 22)).save(
                output, format="JPEG", quality=96, subsampling=0, optimize=False
            )
        clean = output.getvalue()
    with Image.open(io.BytesIO(clean)) as im:
        row.update(
            sha256=photos.sha256(clean),
            width=im.width,
            height=im.height,
            phash=photos.phash(im),
        )
    return row, raw, clean


@pytest.mark.parametrize("crop", [False, True])
def test_prepare_matches_pixels_and_hash(crop):
    row, raw, clean = synthetic_photo(crop)
    assert photos.prepare(row, raw) == clean
    with pytest.raises(ValueError, match="bản tải"):
        photos.prepare(row, raw[:-1])
    with pytest.raises(ValueError, match="khung cắt"):
        photos.prepare(dict(row, crop_xyxy="-1 0 5 7"), raw)


def test_fetch_only_missing_and_keep_local_csv(tmp_path, monkeypatch):
    monkeypatch.setattr(photos, "ROOT", tmp_path.resolve())
    source = photos.APPLIANCES
    row, raw, clean = synthetic_photo()
    calls = []

    def fetch(item):
        calls.append(item["file"])
        return photos.prepare(item, raw)

    monkeypatch.setattr(photos, "acquire", fetch)
    data = b"file\r\nimages/wm1.jpg\r\n"
    for download in (True, False, True):
        photos.process(source, source.root, data, [row], fetch=download)
    assert calls == [row["file"]]
    assert (source.root / source.name).read_bytes() == data
    target = source.root / row["file"]
    assert target.read_bytes() == clean
    target.write_bytes(b"sai")
    with pytest.raises(ValueError, match="SHA-256"):
        photos.process(source, source.root, data, [row], fetch=True)
    assert target.read_bytes() == b"sai"


@pytest.mark.parametrize(
    "name",
    [
        "../wm1.jpg",
        "images/../../wm1.jpg",
        r"images\wm1.jpg",
        "C:/wm1.jpg",
        "/wm1.jpg",
        "images/wm1.jpg:t",
    ],
)
def test_image_path_rejects_escape(name):
    with pytest.raises(ValueError, match="Tên ảnh"):
        photos.image_path(photos.APPLIANCES.root, name)


def test_refuse_outside_root_or_manifest(tmp_path, monkeypatch):
    monkeypatch.setattr(photos, "ROOT", tmp_path.resolve())
    source = photos.APPLIANCES
    with pytest.raises(ValueError, match="nằm ngoài"):
        photos.catalog(tmp_path / "ngoai.csv")
    for path in (tmp_path / "ngoai", source.root / ".." / ".." / "ngoai"):
        with pytest.raises(ValueError, match="nằm ngoài"):
            photos.process(source, path, b"", [synthetic_photo()[0]], fetch=True)
    assert not (tmp_path / "ngoai").exists()


def test_refuse_link_in_parent_even_when_target_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(photos, "ROOT", tmp_path.resolve())
    source = panels.PANELS
    linked = source.root / "images"
    monkeypatch.setattr(Path, "is_junction", lambda path: path == linked)
    with pytest.raises(ValueError, match="liên kết"):
        photos.process(source, source.root, b"", [synthetic_photo()[0]], fetch=True)
    assert not source.root.exists()


def test_refuse_hard_link_before_read(tmp_path, monkeypatch):
    monkeypatch.setattr(photos, "ROOT", tmp_path.resolve())
    source = photos.APPLIANCES
    row, _, clean = synthetic_photo()
    outside = tmp_path / "ngoai.jpg"
    outside.write_bytes(clean)
    target = source.root / row["file"]
    target.parent.mkdir(parents=True)
    target.hardlink_to(outside)
    with pytest.raises(ValueError, match="liên kết"):
        photos.process(source, source.root, b"", [row], fetch=True)
    assert outside.read_bytes() == clean
