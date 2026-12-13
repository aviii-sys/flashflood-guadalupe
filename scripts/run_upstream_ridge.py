"""Compare local-stage and upstream-stage ridge forecasts on chronological folds."""

import argparse
import json
from pathlib import Path

import pandas as pd

from flashflood.observation_replay import DEFAULT_STALE_AFTER_MINUTES, STATION, load_observations
from flashflood.upstream_ridge import UPSTREAM_STATIONS, run_comparison


def _training_window(text: str) -> tuple[pd.Timestamp, pd.Timestamp]:
    try:
        start, end = pd.to_datetime(text.split("/"), utc=True, format="mixed")
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Training window must use UTC START/END") from exc
    return start, end


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path, required=True, help=f"Stage CSV or archive directory for {STATION}")
    parser.add_argument("--upstream-directory", type=Path, help="Folder of station-specific stage CSVs")
    parser.add_argument("--upstream-station", action="append", help="Gauge ID, repeatable. Defaults to seven long-record gauges")
    parser.add_argument("--fold-spec", type=Path, default=Path("reports/phase1d/fold_specification.csv"))
    parser.add_argument("--simulated-delay-minutes", type=int, help="Required when receipt timestamps are absent")
    parser.add_argument("--stale-after-minutes", type=int, default=DEFAULT_STALE_AFTER_MINUTES)
    warning = parser.add_mutually_exclusive_group()
    warning.add_argument("--direct-warning", action="store_true", help="Fit rapid-rise classifiers for the one-hour target")
    warning.add_argument("--onset-warning", action="store_true", help="Fit classifiers for rapid-rise onset within the next hour")
    parser.add_argument("--radar-rainfall", type=Path, help="MRMS basin CSV for matched local, rainfall and combined runs")
    parser.add_argument("--radar-history", action="store_true",
                        help="Add a Ridge variant with 3 h and 6 h totals from consecutive hourly MRMS frames")
    parser.add_argument("--local-and-radar-only", action="store_true",
                        help="Compare local stage with local stage plus radar, without an upstream model")
    parser.add_argument("--radar-training-backfill-delay-minutes", type=int,
                        help="Explicit simulated receipt delay for re-uploaded radar frames in training only")
    parser.add_argument("--training-window", type=_training_window, action="append",
                        help="UTC START/END within the training period, repeatable for sampled windows")
    parser.add_argument("--calibrate-ridge-warning", action="store_true",
                        help="Choose predicted-rise thresholds on validation under the local ridge false-alarm cap")
    parser.add_argument("--allow-lower-ridge-thresholds", action="store_true",
                        help="Calibrate ridge warnings with additional predicted-rise thresholds below 4 ft")
    parser.add_argument("--out", type=Path, required=True, help="New directory for the comparison output")
    args = parser.parse_args()

    if args.out.exists():
        parser.error(f"Output directory already exists: {args.out}")
    if args.local_and_radar_only and not args.radar_rainfall:
        parser.error("--local-and-radar-only requires --radar-rainfall")
    if args.radar_history and not args.radar_rainfall:
        parser.error("--radar-history requires --radar-rainfall")
    stations = () if args.local_and_radar_only else args.upstream_station or UPSTREAM_STATIONS
    if len(stations) != len(set(stations)) or any(len(s) != 8 or not s.isdecimal() for s in stations):
        parser.error("Upstream station IDs must be distinct eight-digit USGS gauge IDs")
    if stations and (args.upstream_directory is None or not args.upstream_directory.is_dir()):
        parser.error("Provide an existing --upstream-directory for an upstream stage comparison")

    try:
        result = run_comparison(
            load_observations(args.local),
            {s: load_observations(args.upstream_directory, station=s) for s in stations},
            pd.read_csv(args.fold_spec), simulated_delay_minutes=args.simulated_delay_minutes,
            stale_after_minutes=args.stale_after_minutes, direct_warning=args.direct_warning,
            onset_warning=args.onset_warning, lower_ridge_thresholds=args.allow_lower_ridge_thresholds,
            radar_observations=pd.read_csv(args.radar_rainfall) if args.radar_rainfall else None,
            radar_history=args.radar_history,
            radar_training_backfill_delay_minutes=args.radar_training_backfill_delay_minutes,
            training_windows=args.training_window, calibrate_ridge_warning=args.calibrate_ridge_warning,
        )
        args.out.mkdir(parents=True, exist_ok=False)
        result.forecasts.to_csv(args.out / "forecasts.csv", index=False)
        result.forecast_metrics.to_csv(args.out / "forecast_metrics.csv", index=False)
        result.event_leads.to_csv(args.out / "event_leads.csv", index=False)
        result.warning_summary.to_csv(args.out / "warning_summary.csv", index=False)
        if result.rain_coverage is not None:
            result.rain_coverage.to_csv(args.out / "radar_coverage.csv", index=False)
        if result.head_event_leads is not None:
            prefix = "onset_warning" if args.onset_warning else "direct_warning"
            result.head_event_leads.to_csv(args.out / f"{prefix}_event_leads.csv", index=False)
            result.head_warning_summary.to_csv(args.out / f"{prefix}_summary.csv", index=False)
            result.head_calibration.to_csv(args.out / f"{prefix}_calibration.csv", index=False)
        if result.calibrated_event_leads is not None:
            result.calibrated_event_leads.to_csv(args.out / "calibrated_event_leads.csv", index=False)
            result.calibrated_warning_summary.to_csv(args.out / "calibrated_warning_summary.csv", index=False)
            result.ridge_threshold_calibration.to_csv(args.out / "ridge_threshold_calibration.csv", index=False)
        config = {
            "local_station": STATION, "upstream_stations": list(stations), "local_source": str(args.local),
            "upstream_directory": str(args.upstream_directory) if stations else None, "fold_spec": str(args.fold_spec),
            "simulated_delay_minutes": args.simulated_delay_minutes, "stale_after_minutes": args.stale_after_minutes,
            "direct_warning": args.direct_warning,
            "radar_rainfall": str(args.radar_rainfall) if args.radar_rainfall else None,
            "radar_training_backfill_delay_minutes": args.radar_training_backfill_delay_minutes,
            "training_windows": [[str(start), str(end)] for start, end in args.training_window or ()],
            "calibrate_ridge_warning": result.calibrated_event_leads is not None,
        }
        if args.radar_history:
            config["radar_history_hours"] = [1, 3, 6]
        if args.onset_warning:
            config["onset_warning"] = True
        if args.allow_lower_ridge_thresholds:
            config["allow_lower_ridge_thresholds"] = True
        (args.out / "config.json").write_text(json.dumps(config, indent=2) + "\n")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    print(f"Wrote {len(result.forecasts)} forecast rows to {args.out}")
    for label, events in (("Ridge", result.event_leads),
                          ("Onset warning" if args.onset_warning else "Direct warning", result.head_event_leads),
                          ("Calibrated ridge", result.calibrated_event_leads)):
        if events is None:
            continue
        for column in events.columns[events.columns.str.endswith("gained_30_minutes")]:
            model = "local plus upstream" if column == "gained_30_minutes" else column.removesuffix("_gained_30_minutes")
            print(f"{label} {model} events with at least 30 additional warning minutes: {events[column].sum()} of {len(events)}")


if __name__ == "__main__":
    main()
