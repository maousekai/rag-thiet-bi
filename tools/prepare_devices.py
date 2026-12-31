"""Đối chiếu ảnh bổ sung với hai bộ phát triển trước khi huấn luyện."""

from tools import prepare_appliances as photos
from tools.prepare_panels import PANELS

DEVICES = photos.Source(
    "devices-v21.csv",
    "devices-v21",
    "cff16642d9412682e450ca36ef5b04bae94ef1b18ba132d21400be6d0b537ade",
    photos.APPLIANCES.labels,
)


def compare(rows):
    old = [
        r
        for source in (photos.APPLIANCES, PANELS)
        for r in photos.load_catalog(source, source.manifest)[1]
    ]
    fields = (
        "file",
        "ref",
        "source_url",
        "download_url",
        "sha256",
        "download_sha256",
        "flickr_id",
    )
    seen = {r[k].rstrip("/") for r in old for k in fields if r[k]}
    hashes = [int(r["phash"], 16) for r in old]
    for r in rows:
        photos.require(
            not any(r[k].rstrip("/") in seen for k in fields if r[k]),
            f"Trùng nguồn ở {r['ref']}",
        )
        photos.require(
            min((int(r["phash"], 16) ^ h).bit_count() for h in hashes) > 10,
            f"Ảnh gần trùng ở {r['ref']}",
        )


def main(argv=None):
    args = photos.options(DEVICES, __doc__).parse_args(argv)
    data, rows = photos.load_catalog(DEVICES, args.manifest)
    compare(rows)
    photos.process(DEVICES, args.root, data, rows, args.fetch)


if __name__ == "__main__":
    main()
