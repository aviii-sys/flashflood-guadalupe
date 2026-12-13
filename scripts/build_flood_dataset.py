"""Build the 15-minute modelling table for USGS 08167500 (Guadalupe River near Spring Branch, TX) with a forward-looking target class.

Inputs : data/raw/usgs_iv/iv_08167500_*.csv (fetch_usgs.py); optional ERA5 basin rainfall (fetch_openmeteo.py --dataset precip,
         cells from build_era5_cells.py). Without rainfall the rain columns are left out and the card says so.
Outputs: data/processed/guadalupe_08167500_15min_dataset.csv.gz (ignored by git, re-creatable) and
         reports/flood_dataset/{DATASET_CARD.md, class_balance.csv, columns.csv} (small, tracked).

Columns
  observation : stage_ft (raw reading), discharge_cfs, stage_code (A/P + qualifiers), provisional, valid (reading above the sensor floor)
  features    : Phase 1A hydrology features (s, d_15m ... d_24h, max24h, max72h) and, if present, ERA5 rain features; every value at t uses data <= t
  targets     : flood_ge10ft_next_{15m,30m,1h,3h} = 1 if the stage reaches >= 10 ft within the horizon, 0 if it stays below, empty if unknown;
                target_class = flood_ge10ft_next_1h (the class chosen for this dataset)
  danger level: official NWS levels for SRGT2 (action 25, flood stage 30, moderate 36, major 39 ft): nws_category_now, above_action_25ft_now,
                above_flood_stage_30ft_now (descriptive, NOT targets), reaches_action_25ft_next_1h, reaches_flood_stage_30ft_next_1h (forward-looking labels)
  context     : stage_ge10ft_now (descriptive: is it already flooding? NOT a target), split (project chronological split), storm_cluster_id (0 = none)

Use split / storm_cluster_id for any model evaluation: a random row split puts neighbouring 15-minute rows of one storm on both sides and inflates scores.
Usage: python scripts/build_flood_dataset.py [--no-rain]
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from flashflood import data, events, splits

OUT = Path("data/processed/guadalupe_08167500_15min_dataset.csv.gz")
REPORT = Path("reports/flood_dataset")
TARGET_H = "1h"


def build(use_rain: bool = True) -> tuple:
    reg = data.load_stage(end=None)                                  # the whole re-fetched record, not the frozen experiment record
    s = reg.s
    df = pd.DataFrame(index=s.index)
    df.index.name = "datetime_utc"
    df["stage_ft"] = reg.stage_ft
    df["discharge_cfs"] = pd.to_numeric(reg.q_cfs, errors="coerce")
    df["stage_code"] = reg.stage_cd.astype("string")
    df["provisional"] = reg.provisional.astype(int)
    df["valid"] = reg.valid.astype(int)
    H = data.hydro_features(s)
    df = df.join(H)
    rain_note = "not included (run with ERA5 rainfall downloaded to add it)"
    if use_rain and Path("data/raw/meta/era5_cells.csv").exists() and Path("data/raw/era5_precip").exists():
        R = data.rain_features(data.load_rain_hourly(end=None), s.index)
        df = df.join(R)
        last = R.rain_1h.last_valid_index()
        rain_note = f"ERA5 basin mean (Open-Meteo), hourly, label = end of hour; available to {last}; reanalysis with ~5 days latency, so retrospective only"
    for h, k in data.HORIZONS.items():
        df[f"flood_ge10ft_next_{h}"] = data.flood_within(reg.stage_ft, k)
    df["target_class"] = df[f"flood_ge10ft_next_{TARGET_H}"]
    df["stage_ge10ft_now"] = pd.array(np.where(reg.stage_ft.notna(), (reg.stage_ft >= data.FLOOD_FT).astype(int), 0), dtype="Int8")
    df["stage_ge10ft_now"] = df["stage_ge10ft_now"].mask(reg.stage_ft.isna())
    # official NWS danger levels (action 25, flood stage 30, moderate 36, major 39 ft): the level crossed now, and whether the next hour reaches them
    df["nws_category_now"] = data.nws_category(reg.stage_ft)
    df["above_action_25ft_now"] = (reg.stage_ft >= data.NWS_STAGES["action"]).astype("Int8").mask(reg.stage_ft.isna())
    df["above_flood_stage_30ft_now"] = (reg.stage_ft >= data.NWS_STAGES["minor"]).astype("Int8").mask(reg.stage_ft.isna())
    df["reaches_action_25ft_next_1h"] = data.flood_within(reg.stage_ft, data.HORIZONS["1h"], data.NWS_STAGES["action"])
    df["reaches_flood_stage_30ft_next_1h"] = data.flood_within(reg.stage_ft, data.HORIZONS["1h"], data.NWS_STAGES["minor"])
    clusters = events.storm_clusters(s)
    cid = np.zeros(len(s), dtype=np.int32)
    for c in clusters.itertuples():
        cid[c.i0:c.i1 + 1] = c.cluster_id
    df["storm_cluster_id"] = cid
    lab, vs, ts = splits.chronological_split(s.index, clusters)
    df["split"] = lab.values
    return df, rain_note, (vs, ts), clusters


def class_balance(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for col in [c for c in df if c.startswith("flood_ge10ft_next_")]:
        for part in ["all", "train", "val", "test"]:
            d = df if part == "all" else df[df.split == part]
            y = d[col]
            onset = (y == 1) & (d.stage_ge10ft_now == 0)
            rows.append({"target": col, "split": part, "rows": len(d), "labelled": int(y.notna().sum()), "positive": int((y == 1).sum()), "negative": int((y == 0).sum()),
                         "unknown": int(y.isna().sum()), "positive_rate": float((y == 1).sum() / max(1, y.notna().sum())), "positive_not_yet_flooding": int(onset.sum()),
                         "storm_clusters_with_positive": int(d.loc[(y == 1).fillna(False).to_numpy(bool), "storm_cluster_id"].replace(0, np.nan).nunique())})
    return pd.DataFrame(rows)


def card(df, bal, rain_note, bounds, clusters) -> str:
    vs, ts = bounds
    t = bal[bal.target == f"flood_ge10ft_next_{TARGET_H}"].set_index("split")
    ev10 = events.exceedance_events(df.s, data.FLOOD_FT)
    lines = [
        "# Dataset card: USGS 08167500 15-minute table with a flood target class",
        "",
        f"Built by `scripts/build_flood_dataset.py` into `{OUT}` (not tracked by git; re-create it with the fetch scripts and this script).",
        "",
        "## Source",
        "- Stage (00065, ft) and discharge (00060, ft3/s): USGS Water Data API `continuous` collection via `scripts/fetch_usgs.py`. Recent values are provisional (`provisional` = 1) and may be revised by USGS.",
        f"- Rainfall: {rain_note}.",
        f"- Period: {df.index.min()} to {df.index.max()} UTC, {len(df):,} regular 15-minute rows; stage observed (valid) on {df.valid.mean():.1%} of them.",
        "",
        "## Target class",
        f"`target_class` = `flood_ge10ft_next_{TARGET_H}`: **1** if the observed stage reaches **>= 10 ft at any time in the next hour** (t, t + 1 h], **0** if all four readings in that hour are observed and below 10 ft, empty if a reading is missing and none of the observed ones reach 10 ft.",
        "The same label is given for 15 min, 30 min and 3 h. 10 ft is the project's experimental threshold, well below the official NWS action stage (25 ft); it is not an official flood category.",
        "",
        f"The record contains {len(ev10)} separate >= 10 ft episodes (merged when < 24 h apart) in {df.storm_cluster_id.iloc[ev10.i0.values].replace(0, np.nan).nunique()} storm clusters"
        f" (of {clusters.shape[0]} storm clusters of any size). The class is rare and the positives come in long runs from a few storms, so the effective sample size is the number of storms, not the number of rows.",
        "",
        "| Split | Rows | Labelled | Positive | Positive rate | Positive but not yet flooding at t | Storm clusters with a positive |",
        "|---|---|---|---|---|---|---|",
    ]
    for part in ["train", "val", "test", "all"]:
        r = t.loc[part]
        lines.append(f"| {part} | {r.rows:,} | {r.labelled:,} | {r.positive:,} | {r.positive_rate:.3%} | {r.positive_not_yet_flooding:,} | {r.storm_clusters_with_positive} |")
    lines += [
        "",
        f"Splits are the project's chronological split (validation from {vs:%Y-%m-%d %H:%M}, test from {ts:%Y-%m-%d %H:%M} UTC, boundaries moved outside storm clusters; `purge` rows sit in the 3 h before the validation start).",
        "",
        "## Official danger levels (NWS flood categories)",
        "The National Weather Service sets fixed stages for this gauge (SRGT2); crossing one means that flood category is reached. Source: `data/raw/meta/nws_gauge.json` (NWPS API).",
        "",
        "| Category | Stage (ft) | 15-min readings at or above | Separate episodes (merged < 24 h) |",
        "|---|---|---|---|",
    ] + [f"| {name} | {thr:g} | {int((df.stage_ft >= thr).sum()):,} | {len(events.exceedance_events(df.s, thr))} |" for name, thr in data.NWS_STAGES.items()] + [
        "",
        f"Highest reading in the table: {df.stage_ft.max():.2f} ft at {df.stage_ft.idxmax()} UTC. Columns: `nws_category_now` (no_flooding / action / minor / moderate / major), "
        "`above_action_25ft_now`, `above_flood_stage_30ft_now` (state at t, NOT targets) and `reaches_action_25ft_next_1h`, `reaches_flood_stage_30ft_next_1h` (labels built like `target_class`, from the next hour).",
        "These official levels are crossed in only a handful of storms, too few to train or evaluate a model on, which is why `target_class` uses the experimental 10 ft level.",
        "",
        "## Cautions",
        "- **Most positives are trivial.** Where the river is already >= 10 ft at t, persistence predicts the label. The column `positive but not yet flooding` counts the rows that need a real warning; evaluate on those separately.",
        "- **Do not use the target columns, or anything computed from future rows, as features.** All feature columns use data up to t only.",
        "- **Do not split rows at random.** Use `split`, or group by `storm_cluster_id`; neighbouring 15-minute rows of one storm are almost identical.",
        "- The 2022+ test period has already been inspected in this project, so results on it are exploratory, not confirmatory.",
        "",
        "Full class counts per horizon and split: `class_balance.csv`; column list: `columns.csv`.",
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-rain", action="store_true")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    df, rain_note, bounds, clusters = build(not a.no_rain)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, float_format="%.4f")
    REPORT.mkdir(parents=True, exist_ok=True)
    bal = class_balance(df)
    bal.to_csv(REPORT / "class_balance.csv", index=False)
    pd.DataFrame({"column": df.columns, "dtype": [str(t) for t in df.dtypes], "non_null": df.notna().sum().values}).to_csv(REPORT / "columns.csv", index=False)
    (REPORT / "DATASET_CARD.md").write_text(card(df, bal, rain_note, bounds, clusters))
    print(f"wrote {out}: {len(df):,} rows x {df.shape[1]} columns ({df.index.min()} -> {df.index.max()})")
    print(bal[bal.target == f"flood_ge10ft_next_{TARGET_H}"].to_string(index=False))


if __name__ == "__main__":
    main()
