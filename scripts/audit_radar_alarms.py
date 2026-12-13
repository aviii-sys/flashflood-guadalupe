"""Trace archived predictions and inputs at the start of each radar warning episode."""

import argparse
import json
from pathlib import Path

import pandas as pd

from flashflood import data, events, upstream_ridge as ridge
from flashflood.observation_replay import load_observations
from flashflood.radar_rainfall import RAIN_COLUMNS


def episode_audit(predictions: pd.DataFrame, stage: pd.Series, model: str, threshold: float) -> pd.DataFrame:
    """Apply the same episode matching and outcome-coverage rules as the ridge comparison."""
    steps = data.HORIZONS[ridge.WARNING_HORIZON]
    tolerance = ridge.MATCH_TOLERANCE_STEPS
    actual_rise = events.rise_series(stage, ridge.RISE_HOURS)
    observed = events.rapid_rise_events(stage, ridge.RISE_FT)
    rises = predictions[f"{model}_stage_ft"] - predictions.alarm_reference_stage_ft
    raw = predictions.alarm_input_available.to_numpy(dtype=bool) & rises.ge(threshold).to_numpy()
    starts, stops = events.alarm_episodes(events.alarm_state(raw))
    positions = stage.index.get_indexer(predictions.index)
    if (positions < 0).any() or (pd.Series(positions).diff().dropna() != 1).any():
        raise ValueError("Warning audit requires one contiguous 15-minute prediction block")

    rows = []
    for start, stop in zip(starts, stops, strict=True):
        begin, end = positions[start], positions[stop]
        _, _, unmatched = events.match(observed, positions[[start]], positions[[stop]], steps, tolerance)
        lo, hi = begin + steps - tolerance, end + steps + tolerance
        fully_observed = lo >= 0 and hi < len(stage) and actual_rise.iloc[lo:hi + 1].notna().all()
        outcome = "matched" if not unmatched else "false_alarm" if fully_observed else "unscorable"
        at_issue = predictions.iloc[start]
        rows.append({
            "episode_start": predictions.index[start], "episode_end": predictions.index[stop],
            "outcome": outcome, "first_target_time": at_issue.target_time,
            "predicted_rise_ft_at_first_alarm": rises.iloc[start],
            "observed_rise_ft_at_first_target": actual_rise.get(at_issue.target_time),
            "max_predicted_rise_ft_in_episode": rises.iloc[start:stop + 1].max(),
            "max_observed_rise_ft_in_match_window": actual_rise.iloc[max(0, lo):hi + 1].max(),
            "observed_local_stage_ft_at_issue": stage.at[predictions.index[start]],
            "local_observation_time_used": at_issue.observation_time,
            "rain_available_time": at_issue.rain_available_time,
            "upstream_gauges_with_features": at_issue.upstream_gauges_with_features,
            **{column: at_issue[column] for column in RAIN_COLUMNS},
        })
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True, help="Existing radar ridge output directory")
    parser.add_argument("--out", type=Path, required=True, help="New directory for audit tables")
    args = parser.parse_args()

    config = json.loads((args.run / "config.json").read_text())
    spec = ridge._fold_spec(pd.read_csv(config["fold_spec"]))
    local = ridge._grid_arrivals(load_observations(Path(config["local_source"])), config["simulated_delay_minutes"], data.FLOOR_FT)
    start = spec.train_start.min().ceil(data.STEP)
    end = spec.test_end.max().floor(data.STEP) + max(data.HORIZONS.values()) * data.STEP
    stage = ridge._stage_by_observation_time(local).reindex(pd.date_range(start, end, freq=data.STEP))
    predictions = pd.read_csv(args.run / "forecasts.csv")
    for column in ("issue_time", "target_time"):
        predictions[column] = pd.to_datetime(predictions[column], utc=True, format="mixed")
    predictions = predictions[predictions.horizon.eq(ridge.WARNING_HORIZON)].set_index("issue_time")

    model = "ridge_rain_upstream"
    episodes = pd.concat([
        episode_audit(block.sort_index(), stage, model, ridge.RISE_FT).assign(fold=fold)
        for fold, block in predictions.groupby("fold")
    ], ignore_index=True)
    if episodes.empty:
        print("No warning episodes to audit")
        return
    issues = pd.DatetimeIndex(episodes.episode_start)
    episodes["local_stage_ft_used"] = ridge._latest_stage(local, issues, config["stale_after_minutes"]).stage_ft.to_numpy()
    upstream = []
    for station in config["upstream_stations"]:
        arrivals = ridge._grid_arrivals(load_observations(Path(config["upstream_directory"]), station),
                                       config["simulated_delay_minutes"], ridge.USGS_MISSING_STAGE_FT)
        inputs = ridge._upstream_features(arrivals, issues, config["stale_after_minutes"])
        upstream.append(inputs.assign(episode_start=issues, station=station, outcome=episodes.outcome.to_numpy()))
    args.out.mkdir(parents=True, exist_ok=False)
    episodes.to_csv(args.out / "alarm_episodes.csv", index=False)
    pd.concat(upstream, ignore_index=True).to_csv(args.out / "upstream_features_at_alarm.csv", index=False)
    print(episodes.outcome.value_counts().to_string())


if __name__ == "__main__":
    main()
