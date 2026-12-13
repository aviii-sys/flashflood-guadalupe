"""Compare 15-minute radar signals before a warning cutoff with rainy controls."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from flashflood import data, events
from flashflood.observation_replay import load_observations, ordered_observations
from flashflood.radar_rainfall import RAIN_ZONES, radar_accumulation_minutes, rain_features
from flashflood.upstream_ridge import MIN_MATCHED_RADAR_COVERAGE, RISE_FT, RISE_HOURS

LOOKBACK = pd.Timedelta(hours=3)
DISPLAY_AFTER = pd.Timedelta(hours=2)
EXTRA_LEAD = pd.Timedelta(minutes=30)
BURST_MM = 1.0


def _window(
    quarter: pd.DataFrame, hourly: pd.DataFrame, stage: pd.Series, cutoff: pd.Timestamp,
) -> pd.DataFrame:
    start = cutoff - LOOKBACK
    end = cutoff + DISPLAY_AFTER
    clock = pd.date_range(start, end, freq=data.STEP)
    observed = stage.reindex(pd.date_range(start - pd.Timedelta(hours=RISE_HOURS), end, freq=data.STEP))
    available = rain_features(quarter, clock).add_prefix("quarter_").join(
        rain_features(hourly, clock).add_prefix("hourly_"),
    )
    return available.assign(
        stage_ft=observed.reindex(clock),
        observed_rise_ft=events.rise_series(observed, RISE_HOURS).reindex(clock),
        minutes_from_cutoff=(clock - cutoff) / pd.Timedelta(minutes=1),
    )


def _first_issue(values: pd.Series, threshold: float):
    return values.index[values.ge(threshold)].min()


def compare_bursts(storm: pd.DataFrame, control: pd.DataFrame, zone: str) -> dict:
    """Screen one zone using only rainfall known by the respective cutoff."""
    before_storm = storm[storm.minutes_from_cutoff.le(0)]
    before_control = control[control.minutes_from_cutoff.le(0)]
    column = f"quarter_{zone}_mm"
    storm_peak = before_storm[column].max()
    control_peak = before_control[column].max()
    storm_coverage = before_storm[column].notna().mean()
    control_coverage = before_control[column].notna().mean()
    adequate = min(storm_coverage, control_coverage) >= MIN_MATCHED_RADAR_COVERAGE
    return {
        "storm_quarter_coverage": storm_coverage, "control_quarter_coverage": control_coverage,
        "storm_peak_quarter_mm_by_cutoff": storm_peak, "control_peak_quarter_mm_by_cutoff": control_peak,
        "storm_peak_hourly_mm_by_cutoff": before_storm[f"hourly_{zone}_mm"].max(),
        "control_peak_hourly_mm_by_cutoff": before_control[f"hourly_{zone}_mm"].max(),
        "storm_first_burst_issue": _first_issue(storm[column], BURST_MM),
        "control_first_burst_issue": _first_issue(control[column], BURST_MM),
        "storm_quarter_mm_at_cutoff": before_storm[column].iloc[-1],
        "storm_quarter_frame_end_at_cutoff": before_storm.quarter_rain_observation_time.iloc[-1],
        "storm_quarter_frame_received_at_cutoff": before_storm.quarter_rain_available_time.iloc[-1],
        "control_peak_observed_3h_rise_ft": control.observed_rise_ft.max(),
        "adequate_coverage": adequate,
        "distinct_early_burst": bool(adequate and storm_peak >= BURST_MM and storm_peak > control_peak),
    }


def audit_cases(cases: pd.DataFrame, quarter: pd.DataFrame, hourly: pd.DataFrame,
                stage: pd.Series) -> tuple[pd.DataFrame, pd.DataFrame]:
    if radar_accumulation_minutes(quarter) != 15 or radar_accumulation_minutes(hourly) != 60:
        raise ValueError("The audit needs distinct 15-minute and 60-minute radar products")
    if cases.empty:
        raise ValueError("Provide at least one storm and its paired controls")
    rows, series = [], []
    for case in cases.itertuples(index=False):
        event = pd.to_datetime(case.event_start, utc=True)
        baseline = pd.to_datetime(case.local_alarm_time, utc=True)
        cutoff = baseline - EXTRA_LEAD
        storm = _window(quarter, hourly, stage, cutoff)
        before_event = storm.loc[:event - data.STEP, "observed_rise_ft"]
        if not storm.loc[event, "observed_rise_ft"] >= RISE_FT or before_event.ge(RISE_FT).any():
            raise ValueError(f"{case.storm} does not match its first observed rapid rise")
        for zone in RAIN_ZONES:
            control_cutoff = pd.to_datetime(getattr(case, f"{zone}_control_cutoff"), utc=True)
            control = _window(quarter, hourly, stage, control_cutoff)
            if control.observed_rise_ft.isna().any() or control.observed_rise_ft.ge(RISE_FT).any():
                raise ValueError(f"{case.storm} {zone} control needs complete stage with no rapid rise")
            rows.append({"storm": case.storm, "zone": zone, "event_start": event, "local_alarm_time": baseline,
                         "storm_cutoff": cutoff, "control_cutoff": control_cutoff,
                         **compare_bursts(storm, control, zone)})
            for role, timeline in (("storm", storm), ("rainy_control", control)):
                series.append(timeline.assign(storm=case.storm, zone=zone, role=role))
    return pd.DataFrame(rows), pd.concat(series).rename_axis("issue_time").reset_index()


def _plot(summary: pd.DataFrame, timeline: pd.DataFrame, path: Path) -> None:
    storms = summary.storm.nunique()
    fig, axes = plt.subplots(storms, len(RAIN_ZONES), figsize=(11, 3 * storms),
                             squeeze=False, layout="constrained")
    zone_titles = {"above_comfort": "Above Comfort", "comfort_to_spring_branch": "Comfort to Spring Branch"}
    for ax, row in zip(axes.flat, summary.itertuples(index=False), strict=True):
        traces = timeline[timeline.storm.eq(row.storm) & timeline.zone.eq(row.zone)]
        for role, color in (("storm", "#195f8a"), ("rainy_control", "#bf5a26")):
            trace = traces[traces.role.eq(role)]
            ax.step(trace.minutes_from_cutoff, trace[f"quarter_{row.zone}_mm"], where="post", color=color,
                    label="Storm" if role == "storm" else "Rainy control")
        ax.axvline(0, color="#4b4b4b", linestyle="--", label="Warning cutoff")
        ax.axvline((row.event_start - row.storm_cutoff) / pd.Timedelta(minutes=1), color="#4b4b4b", linestyle=":",
                   label="Storm rapid rise")
        ax.set(title=f"{row.storm.replace('_', ' ').title()} · {zone_titles[row.zone]}",
               xlabel="Minutes relative to cutoff", ylabel="Available 15-minute rain (mm)")
    axes[0, 0].legend(loc="upper left", fontsize=8)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=Path("experiments/radar_15min_timing_cases.csv"))
    parser.add_argument("--local", type=Path, required=True)
    parser.add_argument("--quarter-hour-radar", type=Path, required=True)
    parser.add_argument("--hourly-radar", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="New audit output directory")
    args = parser.parse_args()
    local = ordered_observations(load_observations(args.local), simulated_delay_minutes=15)
    stage = local.drop_duplicates("observation_time", keep="last").set_index("observation_time").stage_ft
    summary, timeline = audit_cases(pd.read_csv(args.cases), pd.read_csv(args.quarter_hour_radar),
                                    pd.read_csv(args.hourly_radar), stage)
    args.out.mkdir(parents=True, exist_ok=False)
    summary.to_csv(args.out / "early_radar_summary.csv", index=False)
    timeline.to_csv(args.out / "early_radar_timeline.csv", index=False)
    _plot(summary, timeline, args.out / "early_radar_timeline.png")
    print(summary[["storm", "zone", "storm_peak_quarter_mm_by_cutoff", "control_peak_quarter_mm_by_cutoff",
                   "adequate_coverage", "distinct_early_burst"]].to_string(index=False))
    passed = summary.groupby("storm").distinct_early_burst.any()
    print(f"{passed.sum()} of {len(passed)} storms had a distinct pre-cutoff burst in at least one zone")


if __name__ == "__main__":
    main()
