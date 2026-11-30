"""Reproduce the supplementary coverage count by trip_id."""
import argparse
from pathlib import Path
import pandas as pd


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--meta", required=True)
    parser.add_argument("--coverage", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    meta = pd.read_csv(args.meta, dtype=str, keep_default_na=False)
    meta["cell_id"] = meta.loai_duong + "_" + meta.co_nguoi
    trips = meta.groupby("cell_id").trip_id.nunique().rename("n_trips")
    coverage = pd.read_csv(args.coverage).merge(trips, on="cell_id", how="left")
    coverage["n_trips"] = coverage.n_trips.fillna(0).astype(int)
    coverage["gap_trips"] = (coverage.target - coverage.n_trips).clip(lower=0)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    coverage.to_csv(args.out, index=False)


if __name__ == "__main__":
    main()
