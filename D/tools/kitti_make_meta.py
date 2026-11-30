"""Tao meta.csv cho de D tu cac drive KITTI raw (ban synced+rectified) da giai nen.

Cau truc KITTI sau khi giai nen (kiem lai tren may ban):
  kitti/2011_09_26/2011_09_26_drive_0048_sync/image_02/data/0000000000.png
                                              image_02/timestamps.txt

Vi du:
  python tools/kitti_make_meta.py --root kitti --camera image_02 --step 2 --max_per_drive 20 \
      --category 2011_09_26_drive_0048=city 2011_09_26_drive_0019=residential \
      --checked_by "Ten nguoi kiem" --out meta.csv

- trip_id   = ten drive (moi drive la mot lan chay xe, khong de chung drive o train va test)
- frame_idx = so thu tu frame goc trong drive (giu nguyen de script de D tinh khoang cach frame)
- loai_duong lay tu --category (ten muc tren trang KITTI raw: city/residential/road/campus/person)
- co_nguoi de TRONG de nhom dien bang mat (co/khong); o trong se thanh "unknown"
- Cot quyen su dung dien san theo trang KITTI; nguoi kiem van phai mo trang chinh thuc va xac nhan.
"""
import argparse
import datetime as dt
from pathlib import Path

import pandas as pd

LICENSE = "CC BY-NC-SA 3.0 (cvlibs.net/datasets/kitti)"
URL = "https://www.cvlibs.net/datasets/kitti/raw_data.php"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, help="thu muc chua cac thu muc ngay 2011_09_26, ...")
    ap.add_argument("--camera", default="image_02", help="image_02 = camera mau trai")
    ap.add_argument("--step", type=int, default=2, help="lay 1 frame moi `step` frame (10 Hz goc)")
    ap.add_argument("--max_per_drive", type=int, default=20)
    ap.add_argument("--category", nargs="+", default=[], help="drive=loai_duong")
    ap.add_argument("--checked_by", default="")
    ap.add_argument("--out", default="meta.csv")
    a = ap.parse_args()

    cat = dict(x.split("=", 1) for x in a.category)
    today = dt.date.today().isoformat()
    root = Path(a.root)
    rows, n = [], 0
    for d in sorted(root.glob(f"*/*_sync/{a.camera}/data")):
        drive = d.parent.parent.name.replace("_sync", "")
        frames = sorted(d.glob("*.png"))[:: a.step][: a.max_per_drive]
        for f in frames:
            n += 1
            rows.append({
                "sample_id": f"k-{n:04d}",
                "file": f.relative_to(root).as_posix(),
                "trip_id": drive,
                "frame_idx": int(f.stem),
                "loai_duong": cat.get(drive, ""),
                "co_nguoi": "",
                "source_name": "KITTI raw (synced+rectified)",
                "source_url": URL,
                "source_version": f"{drive}_sync/{a.camera}",
                "source_item_id": f"{drive}/{a.camera}/{f.name}",
                "access_date": today,
                "license_ref": LICENSE,
                "rights_status": "review",   # doi thanh allowed sau khi nguoi kiem xac nhan
                "approved_use": "lab, phi thuong mai",
                "rights_checked_on": "",
                "rights_checked_by": a.checked_by,
                "share_allowed": "no",       # khong day anh goc len repo; chi nop ID + checksum
                "transformations": f"subsample step={a.step}",
                "role": "pool",
            })
        print(f"{drive}: {len(frames)} frame, loai_duong={cat.get(drive, '(chua khai bao)')}")
    if not rows:
        raise SystemExit(f"Khong tim thay anh theo mau {root}/*/*_sync/{a.camera}/data/*.png")
    pd.DataFrame(rows).to_csv(a.out, index=False)
    print(f"Da ghi {len(rows)} dong vao {a.out}")


if __name__ == "__main__":
    main()
