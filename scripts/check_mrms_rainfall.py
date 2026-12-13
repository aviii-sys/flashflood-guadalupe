"""Check radar availability for a historical rapid rise and a rainy control period."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from flashflood import data, events
from flashflood.observation_replay import load_observations, ordered_observations
from flashflood.radar_rainfall import RAIN_COLUMNS, radar_arrivals, rain_features
from flashflood.upstream_ridge import MIN_MATCHED_RADAR_COVERAGE, RISE_FT, RISE_HOURS

CASES = [
    ("July 5 rapid rise", "2025-07-04T22:00Z", "2025-07-05T06:00Z"),
    ("July 7–8 rainy control", "2025-07-07T00:00Z", "2025-07-08T23:45Z"),
]
DIAGNOSTIC_RAIN_MM = 1.0
DIAGNOSTIC_LEAD_MINUTES = 30


def _check_case(name: str, start: pd.Timestamp, end: pd.Timestamp, stage: pd.Series,
                radar: pd.DataFrame, *, storm: bool) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    grid = pd.date_range(start - pd.Timedelta(hours=RISE_HOURS), end, freq=data.STEP)
    actual = stage.reindex(grid)
    actual_rise = events.rise_series(actual, RISE_HOURS).loc[start:end]
    if actual_rise.isna().any():
        raise ValueError(f"{name} has gaps in observed rise and cannot verify the outcome")
    crossed = actual_rise[actual_rise >= RISE_FT]
    if storm == crossed.empty:
        raise ValueError(f"{name} does not match its expected rapid-rise or control outcome")

    features = rain_features(radar, actual_rise.index)
    complete = features.rain_input_quality.eq("ok").mean()
    if complete < MIN_MATCHED_RADAR_COVERAGE:
        raise ValueError(f"{name} has only {complete:.1%} usable radar coverage")
    timeline = features.assign(case=name, stage_ft=actual.loc[start:end], observed_rise_3h_ft=actual_rise)
    arrivals = radar_arrivals(radar)
    arrivals = arrivals.loc[arrivals.available_time.between(start, end)].copy()
    radar_signal = arrivals.loc[arrivals[list(RAIN_COLUMNS)].max(axis=1).ge(DIAGNOSTIC_RAIN_MM)]
    if not storm and radar_signal.empty:
        raise ValueError(f"{name} has no archive-available rainfall reaching the diagnostic {DIAGNOSTIC_RAIN_MM} mm")
    first_rise = crossed.index[0] if storm else pd.NaT
    cutoff = first_rise - pd.Timedelta(minutes=DIAGNOSTIC_LEAD_MINUTES) if storm else pd.NaT
    first_rain = radar_signal.available_time.min()
    return timeline, arrivals, {
        "case": name, "first_rapid_rise_time": first_rise, "warning_cutoff_time": cutoff,
        "first_rain_signal_available_time": first_rain,
        "rain_available_by_warning_cutoff": bool(first_rain <= cutoff) if storm else None,
        "max_above_comfort_mm": arrivals[RAIN_COLUMNS[0]].max(),
        "max_comfort_to_spring_branch_mm": arrivals[RAIN_COLUMNS[1]].max(),
        "max_observed_rise_3h_ft": actual_rise.max(), "radar_coverage": complete,
    }


def _plot(results: list[tuple], path: Path) -> None:
    fig, axes = plt.subplots(2, 1, figsize=(10, 6.8), layout="constrained")
    for ax, (timeline, arrivals, summary) in zip(axes, results, strict=True):
        ax.plot(timeline.index, timeline.stage_ft, color="#263c57", label="Observed stage")
        ax.set_ylabel("Stage (ft)")
        rain_ax = ax.twinx()
        for column, label, color in zip(RAIN_COLUMNS, ("Above Comfort", "Comfort to Spring Branch"),
                                        ("#007e75", "#c05a20"), strict=True):
            rain_ax.plot(arrivals.available_time, arrivals[column], ".-", color=color, label=label, alpha=0.85)
        rain_ax.set_ylabel("Available one-hour rainfall (mm)")
        if pd.notna(summary["first_rapid_rise_time"]):
            ax.axvline(summary["first_rapid_rise_time"], color="#9f2e35", label="Rapid-rise criterion")
            ax.axvline(summary["warning_cutoff_time"], color="#555555", linestyle="--", label="30-minute cutoff")
        ax.set_xlim(timeline.index[0], timeline.index[-1])
        ax.set_title(summary["case"], loc="left")
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d %H:%M"))
        ax.set_xlabel("UTC")
        handles, labels = ax.get_legend_handles_labels()
        rain_handles, rain_labels = rain_ax.get_legend_handles_labels()
        ax.legend(handles + rain_handles, labels + rain_labels, loc="upper left", fontsize=8)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path, required=True)
    parser.add_argument("--storm-radar", type=Path, required=True)
    parser.add_argument("--control-radar", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    local = ordered_observations(load_observations(args.local), simulated_delay_minutes=15)
    stage = local.drop_duplicates("observation_time", keep="last").set_index("observation_time").stage_ft
    results = [
        _check_case(name, pd.Timestamp(start), pd.Timestamp(end), stage, pd.read_csv(path), storm=i == 0)
        for i, ((name, start, end), path) in enumerate(zip(CASES, (args.storm_radar, args.control_radar), strict=True))
    ]
    args.out.mkdir(parents=True, exist_ok=False)
    pd.concat([timeline for timeline, _, _ in results]).to_csv(args.out / "radar_case_timeline.csv")
    pd.DataFrame([summary for _, _, summary in results]).to_csv(args.out / "radar_case_summary.csv", index=False)
    _plot(results, args.out / "radar_case_timeline.png")
    print(pd.DataFrame([summary for _, _, summary in results]).to_string(index=False))


if __name__ == "__main__":
    main()
