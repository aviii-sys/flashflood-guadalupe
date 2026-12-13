"""Fetch USGS 15-minute stage (00065, ft) and discharge (00060, ft3/s) for station 08167500 in yearly chunks.

Source: the USGS Water Data API `continuous` collection (api.waterdata.usgs.gov, via dataretrieval.waterdata). The legacy NWIS
Water Services (waterservices.usgs.gov) that this script used originally stopped responding in December 2026. The files keep the
layout of the legacy IV files, so data.load_stage reads them unchanged: index = UTC timestamp, columns 00065, 00065_cd, 00060,
00060_cd. A *_cd value is the approval status (A = approved, P = provisional) followed by any qualifiers, e.g. "P:Ice".

Saved to data/raw/usgs_iv/ (resumable; existing complete years are skipped unless --force; the current year is always re-fetched).
Usage: python scripts/fetch_usgs.py --start 2007-10-02 [--end YYYY-MM-DD]
"""
import argparse
import time
import warnings
from datetime import date
from pathlib import Path

import pandas as pd

warnings.filterwarnings("ignore")
from dataretrieval import waterdata  # noqa: E402

SITE = "08167500"
PARAMS = ["00065", "00060"]  # gage height (ft), discharge (ft3/s)
APPROVAL = {"Approved": "A", "Provisional": "P"}


def chunks(start: date, end: date):
    s = start
    while s <= end:
        e = min(date(s.year, 12, 31), end)
        yield s, e
        s = date(s.year + 1, 1, 1)


def code(approval, qualifier) -> str:
    """Legacy-style code: 'A' or 'P', plus ':'-joined qualifiers when present."""
    c = APPROVAL.get(str(approval), str(approval)[:1] or "?")
    if qualifier is None or (isinstance(qualifier, float) and pd.isna(qualifier)):
        return c
    q = [str(x) for x in qualifier] if isinstance(qualifier, (list, tuple)) else [str(qualifier)]
    q = [x for x in q if x and x not in ("None", "nan", "[]")]
    return ":".join([c, *q])


def to_legacy(df: pd.DataFrame, params) -> tuple:
    """Long API rows -> one row per timestamp with value and code columns per parameter; returns (wide, n_conflicts)."""
    df = df.copy()
    df["cd"] = [code(a, q) for a, q in zip(df.approval_status, df.qualifier)]
    df = df.drop_duplicates(["parameter_code", "time", "value", "cd"])
    dup = df.duplicated(["parameter_code", "time"], keep=False)
    n_conf = int(dup.sum())
    if n_conf:   # two time series disagree at one timestamp: prefer approved values, then the first listed
        df = df.assign(_rank=(df.cd.str[0] != "A").astype(int)).sort_values(["parameter_code", "time", "_rank"]).drop_duplicates(["parameter_code", "time"])
    parts = []
    for p in params:
        sub = df[df.parameter_code == p].set_index("time")
        parts.append(pd.DataFrame({p: pd.to_numeric(sub.value, errors="coerce"), f"{p}_cd": sub.cd}))
    wide = pd.concat(parts, axis=1).sort_index()
    wide.index = pd.DatetimeIndex(wide.index).tz_convert("UTC")
    wide.index.name = "datetime"
    return wide, n_conf


def fetch(s: date, e: date, params, retries: int = 4) -> pd.DataFrame:
    for attempt in range(retries):
        try:
            df, _ = waterdata.get_continuous(monitoring_location_id=f"USGS-{SITE}", parameter_code=params,
                                             time=f"{s}T00:00:00Z/{e}T23:59:59Z",
                                             properties=["parameter_code", "time", "value", "approval_status", "qualifier"])
            return df
        except Exception as ex:  # transient API / rate-limit errors: back off and retry
            wait = 30 * (attempt + 1)
            print(f"  {s}..{e} attempt {attempt + 1} failed ({repr(ex)[:150]}); retrying in {wait}s", flush=True)
            time.sleep(wait)
    raise RuntimeError(f"{s}..{e}: giving up after {retries} attempts")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2007-10-02")
    ap.add_argument("--end", default=str(date.today()))
    ap.add_argument("--out", default="data/raw/usgs_iv")
    ap.add_argument("--params", default=",".join(PARAMS), help="comma-separated USGS parameter codes")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    params = args.params.split(",")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for s, e in chunks(date.fromisoformat(args.start), date.fromisoformat(args.end)):
        path = out / f"iv_{SITE}_{s}_{e}.csv"
        # re-fetch the current (incomplete) year every time
        if path.exists() and not args.force and e < date.today():
            print("skip", path.name)
            continue
        try:
            raw = fetch(s, e, params)
        except Exception as ex:  # keep going, record failure
            print("FAILED", s, e, repr(ex)[:200], flush=True)
            continue
        if raw.empty:
            print(f"{path.name}: no data returned", flush=True)
            continue
        wide, n_conf = to_legacy(raw, params)
        tmp = path.with_suffix(".csv.partial")
        wide.to_csv(tmp)
        tmp.replace(path)
        prov = (wide["00065_cd"].astype(str).str.startswith("P")).mean() if "00065_cd" in wide else float("nan")
        print(f"{path.name}: {len(wide)} rows ({wide.index.min()} -> {wide.index.max()}), provisional stage {prov:.1%}"
              + (f", {n_conf} conflicting duplicate readings resolved" if n_conf else ""), flush=True)


if __name__ == "__main__":
    main()
