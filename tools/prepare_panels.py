"""Tái tạo hoặc kiểm tra tập phát triển cận cảnh thiết bị."""

from pathlib import Path

from tools import prepare_appliances as photos

PANELS = photos.Source(
    "panels.csv",
    "panels-ho-tro",
    "5c7d3bc8f268a1049b7a0263981ac15f5c0c70d4ccdc0040135b62ed3b18263e",
    frozenset(("washer_panel", "ac_panel", "appliance_label", "ac_remote", "other")),
    panels=True,
)


def catalog(manifest):
    return photos.load_catalog(PANELS, manifest)[1]


def compare_whole(rows, manifest):
    """Chỉ đối chiếu với bản 120 ảnh toàn cảnh dùng cho phát triển."""
    whole = photos.catalog(manifest)
    refs = {rec["ref"] for rec in whole}
    smallest = 64
    linked = 0
    for row in rows:
        ref = row["ref"]
        related = row["related_appliance_ref"]
        if related:
            photos.require(
                related in refs, f"{ref} tham chiếu mã toàn cảnh không tồn tại"
            )
            linked += 1
        for rec in whole:
            for key in ("file", "ref", "source_url", "download_url", "flickr_id"):
                photos.require(
                    not row[key] or row[key] != rec[key],
                    f"{ref} trùng {key} với {rec['ref']}",
                )
            left = {row["sha256"], row["download_sha256"]}
            right = {rec["sha256"], rec["download_sha256"]}
            photos.require(left.isdisjoint(right), f"{ref} trùng tệp với {rec['ref']}")
            distance = (int(row["phash"], 16) ^ int(rec["phash"], 16)).bit_count()
            photos.require(
                distance > 10,
                f"Cần xem lại {ref} và {rec['ref']}, khoảng cách {distance}",
            )
            smallest = min(smallest, distance)
    print(
        f"Đã đối chiếu {len(whole)} ảnh toàn cảnh. Khoảng cách nhỏ nhất {smallest}, "
        f"có {linked} ảnh khác góc đã đánh dấu để ghép nhóm."
    )


def main(argv=None):
    parser = photos.options(PANELS, __doc__)
    parser.add_argument(
        "--whole-manifest",
        type=Path,
        nargs="?",
        const=photos.APPLIANCES.manifest,
        help="Đối chiếu thêm với danh mục 120 ảnh, mặc định docs/appliances.csv",
    )
    args = parser.parse_args(argv)
    data, rows = photos.load_catalog(PANELS, args.manifest)
    if args.whole_manifest is not None:
        compare_whole(rows, args.whole_manifest)
    photos.process(PANELS, args.root, data, rows, args.fetch)


if __name__ == "__main__":
    main()
