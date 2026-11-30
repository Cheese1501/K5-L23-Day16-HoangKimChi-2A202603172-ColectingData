"""Day 16 - De D: tim lo hong do phu bi che boi anh gan trung.

Dau vao
  --meta   CSV, moi dong mot anh. Cot bat buoc:
             sample_id, file, trip_id, frame_idx
           Cot truc do phu (vi du thoi_diem, thoi_tiet) khai bao bang --axes.
           O trong / thieu  -> "unknown".
           Cac cot manifest (source_name, source_url, ...) neu co se duoc
           chep sang data_manifest.csv.
  --images thu muc chua anh (cot `file` la duong dan tuong doi trong do).
  --quota  CSV  cell_id,target  (dinh dang giong evidence/quota.csv).

Dau ra (trong --out)
  evidence/observations.csv   sample_id,cell_id,scene_id
  evidence/pairs_to_check.csv cap anh can kiem bang mat (dien cot near_duplicate)
  pair_sheets/*.png           anh ghep tung cap de kiem bang mat
  coverage_before_after.csv   so anh truoc gop vs so canh sau gop, so canh thieu
  threshold_sweep.csv         so canh uoc luong theo nguong Hamming (do nhay)
  data_manifest.csv           khung manifest tu metadata
  summary.md                  bang tom tat de dan vao bao cao

Quy tac gop (anchor-based, tranh "noi chuoi" ca chuyen xe thanh 1 canh):
  Trong moi trip_id, sap xep theo frame_idx. Anh dau tien la anchor cua canh.
  Anh tiep theo thuoc cung canh neu:
     hamming(pHash(anh), pHash(anchor)) <= T  va  frame_idx - frame_anchor <= G
  Neu khong, mo canh moi voi anh do la anchor.
  Anh trung chinh xac (cung SHA-256) luon duoc gop, ke ca khac trip.
  Ket qua la canh UOC LUONG (scene_basis = estimate) cho toi khi nhom xac minh.
"""
import argparse
import hashlib
import json
import random
from pathlib import Path

import imagehash
import pandas as pd
from PIL import Image

MANIFEST_COLS = [
    "sample_id", "source_name", "source_url", "source_version", "source_item_id",
    "access_date", "license_ref", "rights_status", "approved_use",
    "rights_checked_on", "rights_checked_by", "share_allowed", "transformations",
    "checksum", "role", "group_id",
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def segment(df, T, G):
    """Tra ve Series scene_id (index giong df) theo quy tac anchor."""
    scene = pd.Series(index=df.index, dtype=object)
    for trip, g in df.sort_values(["trip_id", "frame_idx"]).groupby("trip_id", sort=False):
        k, anchor = 0, None
        for idx, row in g.iterrows():
            if (anchor is None
                    or row.phash - anchor.phash > T
                    or row.frame_idx - anchor.frame_idx > G):
                k += 1
                anchor = row
            scene[idx] = f"{trip}-s{k:03d}"
    # trung chinh xac: dua ve cung scene_id dau tien gap
    first = {}
    for idx in df.index:
        s = df.at[idx, "sha"]
        if s in first:
            scene[idx] = scene[first[s]]
        else:
            first[s] = idx
    return scene


def make_cell(df, axes):
    def cell(row):
        vals = [str(row[a]) for a in axes]
        return "unknown" if "unknown" in vals else "_".join(vals)
    return df.apply(cell, axis=1)


def pair_sheet(a, b, out_png, title):
    ia, ib = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    h = 240
    ia = ia.resize((int(ia.width * h / ia.height), h))
    ib = ib.resize((int(ib.width * h / ib.height), h))
    sheet = Image.new("RGB", (ia.width + ib.width + 10, h + 24), "white")
    sheet.paste(ia, (0, 24))
    sheet.paste(ib, (ia.width + 10, 24))
    from PIL import ImageDraw
    ImageDraw.Draw(sheet).text((4, 4), title, fill="black")
    sheet.save(out_png)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--meta", required=True)
    ap.add_argument("--images", required=True)
    ap.add_argument("--quota", required=True)
    ap.add_argument("--axes", nargs="+", required=True, help="vd: thoi_diem thoi_tiet")
    ap.add_argument("--out", default="out_D")
    ap.add_argument("--T", type=int, default=10, help="nguong Hamming pHash (0-64)")
    ap.add_argument("--G", type=int, default=50, help="khoang cach frame toi da trong 1 canh")
    ap.add_argument("--n_check", type=int, default=15, help="so cap moi loai de kiem bang mat")
    ap.add_argument("--seed", type=int, default=16)
    args = ap.parse_args()

    out = Path(args.out)
    (out / "evidence").mkdir(parents=True, exist_ok=True)
    (out / "pair_sheets").mkdir(exist_ok=True)
    rng = random.Random(args.seed)

    m = pd.read_csv(args.meta, dtype=str, keep_default_na=False)
    for c in ["sample_id", "file", "trip_id", "frame_idx", *args.axes]:
        if c not in m.columns:
            raise SystemExit(f"Thieu cot '{c}' trong {args.meta}")
    assert m.sample_id.is_unique, "sample_id bi trung"
    m["frame_idx"] = m.frame_idx.astype(int)
    for a in args.axes:
        m[a] = m[a].str.strip().replace("", "unknown")

    img_dir = Path(args.images)
    m["path"] = m.file.map(lambda f: str(img_dir / f))
    m["sha"] = m.path.map(sha256)
    m["phash"] = m.path.map(lambda p: imagehash.phash(Image.open(p)))
    m["cell_id"] = make_cell(m, args.axes)

    # 1) Phan nhom canh uoc luong
    m["scene_id"] = segment(m, args.T, args.G)
    m[["sample_id", "cell_id", "scene_id"]].to_csv(
        out / "evidence/observations.csv", index=False)

    # 2) Do nhay theo nguong T (thu thach bo sung)
    sweep = [{"T": t, "n_images": len(m), "n_scenes_est": segment(m, t, args.G).nunique()}
             for t in [0, 4, 6, 8, 10, 12, 16, 20]]
    pd.DataFrame(sweep).to_csv(out / "threshold_sweep.csv", index=False)

    # 3) Ma tran truoc / sau gop, so voi quota
    q = pd.read_csv(args.quota)
    before = m.groupby("cell_id").sample_id.count().rename("n_images")
    after = m.groupby("cell_id").scene_id.nunique().rename("n_scenes")
    cov = q.merge(before, on="cell_id", how="left").merge(after, on="cell_id", how="left")
    cov[["n_images", "n_scenes"]] = cov[["n_images", "n_scenes"]].fillna(0).astype(int)
    cov["gap_if_count_images"] = (cov.target - cov.n_images).clip(lower=0)
    cov["gap_scenes"] = (cov.target - cov.n_scenes).clip(lower=0)
    extra = sorted(set(m.cell_id) - set(q.cell_id))  # gom unknown va o ngoai quota
    for c in extra:
        cov.loc[len(cov)] = [c, None, int(before[c]), int(after[c]), None, None]
    cov.to_csv(out / "coverage_before_after.csv", index=False)

    # 4) Cap anh can kiem bang mat: cap da gop + cap khong gop nhung gan nguong
    rows = []
    grouped_pairs = []
    for s, g in m.groupby("scene_id"):
        ids = list(g.index)
        if len(ids) >= 2:
            a, b = rng.sample(ids, 2)
            grouped_pairs.append((a, b))
    rng.shuffle(grouped_pairs)
    border = []
    srt = m.sort_values(["trip_id", "frame_idx"])
    prev = None
    for idx, row in srt.iterrows():
        if prev is not None and prev.trip_id == row.trip_id and prev.scene_id != row.scene_id:
            border.append((prev.name, idx))
        prev = row
    rng.shuffle(border)
    for kind, pairs, flag in [("grouped", grouped_pairs, "true"), ("split", border, "false")]:
        for a, b in pairs[: args.n_check]:
            la, lb = m.at[a, "sample_id"], m.at[b, "sample_id"]
            d = m.at[a, "phash"] - m.at[b, "phash"]
            png = f"pair_sheets/{la}__{lb}.png"
            pair_sheet(m.at[a, "path"], m.at[b, "path"], out / png,
                       f"{la} | {lb} | hamming={d} | grouped={flag}")
            rows.append({"left_id": la, "right_id": lb, "grouped": flag,
                         "near_duplicate": "", "reference": png, "hamming": d})
    pd.DataFrame(rows).to_csv(out / "evidence/pairs_to_check.csv", index=False)

    # 5) Khung manifest
    man = pd.DataFrame({c: (m[c] if c in m.columns else "") for c in MANIFEST_COLS})
    man["checksum"] = "sha256:" + m.sha
    man["group_id"] = m.trip_id  # chuyen/phien thu; doi thanh scene_id da xac minh neu co
    man.to_csv(out / "data_manifest.csv", index=False)

    # 6) Tom tat
    n_exact = len(m) - m.sha.nunique()
    in_quota = cov[cov.target.notna()]
    lines = [
        f"# Tom tat de D (T={args.T}, G={args.G}, seed={args.seed})",
        "",
        f"- So anh truoc gop: **{len(m)}**; trung chinh xac (SHA-256): {n_exact}",
        f"- So canh uoc luong sau gop: **{m.scene_id.nunique()}** "
        f"(tu {m.trip_id.nunique()} trip_id)",
        f"- Anh o `unknown`: {int((m.cell_id == 'unknown').sum())}",
        f"- Tong so luot canh con thieu (theo o): **{int(in_quota.gap_scenes.sum())}** "
        f"(neu dem theo anh se chi thieu {int(in_quota.gap_if_count_images.sum())})",
        "",
        "| cell_id | target | n_images | n_scenes | thieu (canh) |",
        "|---|---|---|---|---|",
    ]
    for _, r in cov.iterrows():
        t = "-" if pd.isna(r.target) else int(r.target)
        gap = "-" if pd.isna(r.gap_scenes) else int(r.gap_scenes)
        lines.append(f"| {r.cell_id} | {t} | {r.n_images} | {r.n_scenes} | {gap} |")
    lines += ["", "Canh la UOC LUONG tu pHash + trip_id cho toi khi kiem bang mat "
              "(scene_basis=estimate)."]
    (out / "summary.md").write_text("\n".join(lines), encoding="utf-8")
    json.dump({"T": args.T, "G": args.G, "seed": args.seed, "axes": args.axes},
              open(out / "run_config.json", "w"))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
