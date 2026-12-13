"""Audit receipt-time radar and stage coverage for proposed chronological windows."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from flashflood import data, events, upstream_ridge as ridge
from flashflood.observation_replay import DEFAULT_STALE_AFTER_MINUTES, load_observations
from flashflood.radar_rainfall import RAIN_COLUMNS, rain_features_for_folds


def coverage_table(local: pd.DataFrame, rainfall: pd.DataFrame, windows: pd.DataFrame, *,
                   stage_delay: int, backfill_delay: int | None) -> pd.DataFrame:
    windows = windows.copy()
    for column in ("start", "end"):
        windows[column] = pd.to_datetime(windows[column], utc=True, format="mixed")
    if windows.empty or windows[["start", "end"]].isna().any().any() or (windows.end < windows.start).any():
        raise ValueError("Coverage windows need chronological start and end times")
    # Include enough history and future outcomes for the three-hour rise at the one-hour target.
    index = pd.date_range(windows.start.min().floor(data.STEP) - pd.Timedelta(hours=3),
                          windows.end.max().ceil(data.STEP) + pd.Timedelta(hours=1), freq=data.STEP)
    local = ridge._grid_arrivals(local, stage_delay, data.FLOOR_FT)
    stage = ridge._stage_by_observation_time(local).reindex(index)
    known_stage = ridge._latest_stage(local, index, DEFAULT_STALE_AFTER_MINUTES).stage_ft.notna()
    actual_rises = events.rise_series(stage, ridge.RISE_HOURS)
    steps = data.HORIZONS[ridge.WARNING_HORIZON]
    target_rises = actual_rises.shift(-steps)
    reference_steps = ridge.RISE_HOURS * data.LAGS["1h"] - steps
    alert_input_known = ridge._known_lag(local, index, reference_steps).notna()
    event_starts = pd.to_datetime(events.rapid_rise_events(stage, ridge.RISE_FT).t0, utc=True)
    observed_time = pd.to_datetime(rainfall.observation_time, utc=True, format="mixed")
    training = np.zeros(len(index), dtype=bool)
    evaluation = np.zeros(len(index), dtype=bool)
    for window in windows.itertuples(index=False):
        if window.partition == "training":
            training |= (index >= window.start) & (index <= window.end)
        else:
            evaluation |= (index >= window.start) & (index <= window.end)
    rain = rain_features_for_folds(rainfall, index, training & ~evaluation, backfill_delay)
    complete = rain.rain_input_quality.eq("ok")
    assumed = rain.rain_availability_source.eq("training_delay_assumed")
    wet = rain[list(RAIN_COLUMNS)].max(axis=1).ge(1.0)
    dry = rain[list(RAIN_COLUMNS)].max(axis=1).le(0.1)

    result = []
    for window in windows.itertuples(index=False):
        block = (index >= window.start) & (index <= window.end)
        available = block & known_stage
        matched = available & complete
        count = int(available.sum())
        coverage = matched.sum() / count if count else 0.0
        scorable = available & alert_input_known & target_rises.notna()
        event_count = int(event_starts.between(window.start, window.end).sum())
        frames = observed_time.between(window.start.floor("h"), window.end.floor("h"))
        non_rise = target_rises.lt(ridge.RISE_FT)
        result.append({
            "window": window.window, "partition": window.partition, "start": window.start, "end": window.end,
            "issue_times": int(block.sum()), "local_stage_usable": count, "radar_frame_rows": int(frames.sum()),
            "both_radar_zones_usable": int(matched.sum()), "radar_coverage_fraction": coverage,
            "training_delay_assumed_issue_times": int((matched & assumed).sum()),
            "archive_radar_issue_times": int((matched & ~assumed).sum()),
            "scorable_local_issue_times": int(scorable.sum()),
            "scorable_radar_issue_times": int((scorable & complete).sum()),
            "observed_rapid_rise_starts": event_count,
            "wet_without_rapid_rise_issue_times": int((matched & wet & non_rise).sum()),
            "dry_without_rapid_rise_issue_times": int((matched & dry & non_rise).sum()),
            "meets_radar_coverage_gate": coverage >= ridge.MIN_MATCHED_RADAR_COVERAGE,
        })
    return pd.DataFrame(result)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", required=True, type=Path)
    parser.add_argument("--radar", required=True, type=Path)
    parser.add_argument("--windows", required=True, type=Path)
    parser.add_argument("--stage-delay-minutes", type=int, default=15)
    parser.add_argument("--radar-training-backfill-delay-minutes", type=int)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    summary = coverage_table(
        load_observations(args.local), pd.read_csv(args.radar), pd.read_csv(args.windows),
        stage_delay=args.stage_delay_minutes, backfill_delay=args.radar_training_backfill_delay_minutes,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x") as target:
        summary.to_csv(target, index=False)
    print(summary[["window", "radar_coverage_fraction", "observed_rapid_rise_starts",
                   "wet_without_rapid_rise_issue_times", "dry_without_rapid_rise_issue_times"]].to_string(index=False))


if __name__ == "__main__":
    main()
