"""Chot bai nop de D: chep ket qua vao thu muc mau va kiem tra dinh dang.

Chay sau khi:
  - da dien cot near_duplicate (true/false) trong out_D/evidence/pairs_to_check.csv
  - da dien cac cot quyen su dung trong out_D/data_manifest.csv

python tools/d16_finalize.py --out out_D --submit D --quota quota.csv
"""
import argparse
import shutil
from pathlib import Path

import pandas as pd

HEAD = {
    "evidence/observations.csv": ["sample_id", "cell_id", "scene_id"],
    "evidence/pairs.csv": ["left_id", "right_id", "grouped", "near_duplicate", "reference"],
    "evidence/quota.csv": ["cell_id", "target"],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out_D")
    ap.add_argument("--submit", default="D", help="thu muc mau nop bai de D")
    ap.add_argument("--quota", required=True)
    a = ap.parse_args()
    out, sub = Path(a.out), Path(a.submit)
    err = []

    p = pd.read_csv(out / "evidence/pairs_to_check.csv", dtype=str, keep_default_na=False)
    for c in ["grouped", "near_duplicate"]:  # Excel hay doi thanh TRUE/True
        p[c] = p[c].str.strip().str.lower()
    bad = p[~p.near_duplicate.isin(["true", "false"])]
    if len(bad):
        err.append(f"{len(bad)} cap chua dien near_duplicate=true/false")
    p[HEAD["evidence/pairs.csv"]].to_csv(sub / "evidence/pairs.csv", index=False)

    shutil.copy(out / "evidence/observations.csv", sub / "evidence/observations.csv")
    q = pd.read_csv(a.quota)
    if not (q.target.astype(int) > 0).all():
        err.append("quota.target phai la so nguyen duong")
    q.to_csv(sub / "evidence/quota.csv", index=False)

    man = pd.read_csv(out / "data_manifest.csv", dtype=str, keep_default_na=False)
    if not man.rights_status.isin(["allowed", "review", "blocked"]).all():
        err.append("rights_status chi dung allowed/review/blocked")
    if not man.share_allowed.isin(["yes", "no", "review"]).all():
        err.append("share_allowed chi dung yes/no/review")
    risky = man[(man.rights_status != "allowed") & (man.role != "excluded")]
    if len(risky):
        err.append(f"{len(risky)} mau chua 'allowed' nhung role khac 'excluded'")
    man.to_csv(sub / "data_manifest.csv", index=False)

    obs = pd.read_csv(sub / "evidence/observations.csv", dtype=str)
    missing = set(obs.sample_id) - set(man.sample_id)
    if missing:
        err.append(f"{len(missing)} sample_id trong observations khong co trong manifest")

    for f, cols in HEAD.items():
        got = list(pd.read_csv(sub / f, nrows=0).columns)
        if got != cols:
            err.append(f"{f}: tieu de cot {got} != {cols}")

    g = p[p.grouped == "true"]
    s = p[p.grouped == "false"]
    print(f"Cap da gop kiem bang mat: {len(g)}; gop sai (grouped=true, near_duplicate=false): "
          f"{(g.near_duplicate == 'false').sum()}")
    print(f"Cap bi tach kiem bang mat: {len(s)}; tach sai (grouped=false, near_duplicate=true): "
          f"{(s.near_duplicate == 'true').sum()}")
    print("OK" if not err else "CAN SUA:\n- " + "\n- ".join(err))


if __name__ == "__main__":
    main()
