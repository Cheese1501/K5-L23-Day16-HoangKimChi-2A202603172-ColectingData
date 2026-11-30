"""De D - thu thach bo sung: gop canh bang embedding va so sanh voi pHash.

Chay SAU d16_trackD.py va SAU khi da dien near_duplicate trong
out_D/evidence/pairs_to_check.csv (cac cap nay la "dap an" kiem bang mat).

  pip install torch torchvision          # ban CPU la du
  python tools/d16_embed_compare.py --meta meta.csv --images kitti --out out_D \
      --axes loai_duong co_nguoi --quota quota.csv --tau 0.90 --G 50

Embedding: ResNet18 (torchvision, trong so ImageNet), bo lop phan loai, lay vector
512 chieu, chuan hoa L2 -> cosine = tich vo huong.
Quy tac gop GIONG pHash (anchor-based) de so sanh cong bang, chi doi thuoc do:
  cung canh neu cos(anh, anchor) >= tau va frame_idx - frame_anchor <= G.

Dau ra (trong --out/embed/)
  embed_scenes.csv          sample_id, cell_id, scene_id_phash, scene_id_embed
  tau_sweep.csv             so canh uoc luong theo tau
  method_compare.csv        do chinh xac 2 phuong phap tren CUNG tap cap da kiem
  coverage_compare.csv      so canh moi o theo tung phuong phap
  disagree_to_check.csv     cap 2 phuong phap quyet dinh khac nhau -> kiem bang mat them
  disagree_sheets/*.png

Luu y: tap cap da kiem duoc lay mau tu ket qua pHash, nen co the thien loi cho pHash.
Kiem them cac cap trong disagree_to_check.csv roi chay lai voi --extra_pairs de giam thien lech.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torchvision
from PIL import Image, ImageDraw


def embed_all(paths, weights, batch=16):
    if weights == "imagenet":
        w = torchvision.models.ResNet18_Weights.IMAGENET1K_V1
        model = torchvision.models.resnet18(weights=w)
        tf = w.transforms()
    else:  # chi de chay thu khi khong tai duoc trong so; KHONG dung cho bai nop
        model = torchvision.models.resnet18(weights=None)
        tf = torchvision.models.ResNet18_Weights.IMAGENET1K_V1.transforms()
    model.fc = torch.nn.Identity()
    model.eval()
    out = []
    with torch.no_grad():
        for i in range(0, len(paths), batch):
            x = torch.stack([tf(Image.open(p).convert("RGB")) for p in paths[i:i + batch]])
            out.append(model(x).numpy())
    e = np.concatenate(out)
    return e / np.linalg.norm(e, axis=1, keepdims=True)


def segment(df, E, tau, G):
    scene = {}
    for trip, g in df.sort_values(["trip_id", "frame_idx"]).groupby("trip_id", sort=False):
        k, anchor = 0, None
        for idx, row in g.iterrows():
            if (anchor is None
                    or float(E[idx] @ E[anchor]) < tau
                    or row.frame_idx - df.at[anchor, "frame_idx"] > G):
                k += 1
                anchor = idx
            scene[idx] = f"{trip}-e{k:03d}"
    return pd.Series(scene)


def score(pairs, col):
    """pairs co cot near_duplicate (dap an) va cot col (quyet dinh cua phuong phap)."""
    tp = int(((pairs[col]) & (pairs.truth)).sum())
    fp = int(((pairs[col]) & (~pairs.truth)).sum())   # gop sai
    fn = int(((~pairs[col]) & (pairs.truth)).sum())   # tach sai
    tn = int(((~pairs[col]) & (~pairs.truth)).sum())
    return {"n_pairs": len(pairs), "gop_dung": tp, "gop_sai": fp, "tach_sai": fn, "tach_dung": tn,
            "precision_gop": f"{tp}/{tp + fp}" if tp + fp else "0/0",
            "recall_gop": f"{tp}/{tp + fn}" if tp + fn else "0/0",
            "accuracy": f"{tp + tn}/{len(pairs)}"}


def sheet(a, b, png, title):
    ia, ib = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    h = 240
    ia = ia.resize((int(ia.width * h / ia.height), h))
    ib = ib.resize((int(ib.width * h / ib.height), h))
    s = Image.new("RGB", (ia.width + ib.width + 10, h + 24), "white")
    s.paste(ia, (0, 24))
    s.paste(ib, (ia.width + 10, 24))
    ImageDraw.Draw(s).text((4, 4), title, fill="black")
    s.save(png)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--meta", required=True)
    ap.add_argument("--images", required=True)
    ap.add_argument("--out", default="out_D")
    ap.add_argument("--axes", nargs="+", required=True)
    ap.add_argument("--quota", required=True)
    ap.add_argument("--tau", type=float, default=0.90)
    ap.add_argument("--G", type=int, default=50)
    ap.add_argument("--weights", choices=["imagenet", "none"], default="imagenet")
    ap.add_argument("--extra_pairs", default=None,
                    help="disagree_to_check.csv da dien near_duplicate, gop vao tap danh gia")
    a = ap.parse_args()
    out = Path(a.out)
    eo = out / "embed"
    (eo / "disagree_sheets").mkdir(parents=True, exist_ok=True)

    m = pd.read_csv(a.meta, dtype=str, keep_default_na=False).reset_index(drop=True)
    m["frame_idx"] = m.frame_idx.astype(int)
    m["path"] = m.file.map(lambda f: str(Path(a.images) / f))
    obs = pd.read_csv(out / "evidence/observations.csv", dtype=str)
    m = m.merge(obs.rename(columns={"scene_id": "scene_phash"}), on="sample_id", how="left")

    E = embed_all(list(m.path), a.weights)
    np.save(eo / "embeddings.npy", E)
    m["scene_embed"] = segment(m, E, a.tau, a.G)
    m[["sample_id", "cell_id", "scene_phash", "scene_embed"]].rename(
        columns={"scene_phash": "scene_id_phash", "scene_embed": "scene_id_embed"}
    ).to_csv(eo / "embed_scenes.csv", index=False)

    sweep = [{"tau": t, "n_images": len(m), "n_scenes_embed": segment(m, E, t, a.G).nunique()}
             for t in [0.70, 0.80, 0.85, 0.90, 0.93, 0.95, 0.97, 0.99]]
    pd.DataFrame(sweep).to_csv(eo / "tau_sweep.csv", index=False)

    # Danh gia tren cap da kiem bang mat
    sid = dict(zip(m.sample_id, m.index))
    p = pd.read_csv(out / "evidence/pairs_to_check.csv", dtype=str, keep_default_na=False)
    if a.extra_pairs:
        p = pd.concat([p, pd.read_csv(a.extra_pairs, dtype=str, keep_default_na=False)])
    p["near_duplicate"] = p.near_duplicate.str.strip().str.lower()
    p = p[p.near_duplicate.isin(["true", "false"])].drop_duplicates(["left_id", "right_id"])
    if p.empty:
        raise SystemExit("Chua co cap nao dien near_duplicate=true/false")
    p["truth"] = p.near_duplicate == "true"
    li, ri = p.left_id.map(sid), p.right_id.map(sid)
    p["phash"] = m.scene_phash.values[li] == m.scene_phash.values[ri]
    p["embed"] = m.scene_embed.values[li] == m.scene_embed.values[ri]
    p["cosine"] = [round(float(E[x] @ E[y]), 4) for x, y in zip(li, ri)]
    res = pd.DataFrame([{"method": "pHash (T tu d16_trackD)", **score(p, "phash")},
                        {"method": f"ResNet18 embedding (tau={a.tau})", **score(p, "embed")}])
    res.to_csv(eo / "method_compare.csv", index=False)

    # Do phu theo tung phuong phap
    q = pd.read_csv(a.quota)
    nb = m.groupby("cell_id").sample_id.count().rename("n_images")
    n1 = m.groupby("cell_id").scene_phash.nunique().rename("n_scenes_phash")
    n2 = m.groupby("cell_id").scene_embed.nunique().rename("n_scenes_embed")
    cov = q.merge(nb, on="cell_id", how="left").merge(n1, on="cell_id", how="left") \
           .merge(n2, on="cell_id", how="left").fillna(0)
    for c in ["n_images", "n_scenes_phash", "n_scenes_embed"]:
        cov[c] = cov[c].astype(int)
    cov["gap_phash"] = (cov.target - cov.n_scenes_phash).clip(lower=0)
    cov["gap_embed"] = (cov.target - cov.n_scenes_embed).clip(lower=0)
    cov.to_csv(eo / "coverage_compare.csv", index=False)

    # Cap lien ke ma hai phuong phap quyet dinh khac nhau -> can kiem them
    rows = []
    srt = m.sort_values(["trip_id", "frame_idx"])
    prev = None
    for idx, r in srt.iterrows():
        if prev is not None and prev.trip_id == r.trip_id:
            same_p = prev.scene_phash == r.scene_phash
            same_e = prev.scene_embed == r.scene_embed
            if same_p != same_e:
                png = f"embed/disagree_sheets/{prev.sample_id}__{r.sample_id}.png"
                sheet(prev.path, r.path, out / png,
                      f"{prev.sample_id}|{r.sample_id} phash_gop={same_p} embed_gop={same_e}")
                rows.append({"left_id": prev.sample_id, "right_id": r.sample_id,
                             "grouped": str(same_p).lower(), "near_duplicate": "",
                             "reference": png, "embed_grouped": str(same_e).lower()})
        prev = r
    pd.DataFrame(rows).to_csv(eo / "disagree_to_check.csv", index=False)

    json.dump({"tau": a.tau, "G": a.G, "weights": a.weights, "model": "resnet18"},
              open(eo / "embed_config.json", "w"))
    print(res.to_string(index=False))
    print()
    print(cov.to_string(index=False))
    print(f"\nSo canh: pHash={m.scene_phash.nunique()}  embedding={m.scene_embed.nunique()}  "
          f"| cap bat dong can kiem them: {len(rows)}")


if __name__ == "__main__":
    main()
