"""Fetch archived USGS stage for Spring Branch and the seven upstream gauges."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

from dataretrieval import waterdata

from flashflood.observation_replay import STATION
from flashflood.upstream_ridge import UPSTREAM_STATIONS


def date_window(value: str) -> tuple[date, date]:
    try:
        start, end = map(date.fromisoformat, value.split("/"))
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Use YYYY-MM-DD/YYYY-MM-DD") from exc
    if end < start or (end - start).days > 366:
        raise argparse.ArgumentTypeError("Use a chronological window of at most one year")
    return start, end


def fetch_window(out: Path, start: date, end: date, stations: tuple[str, ...]) -> None:
    paths = {site: out / f"{site}_{start}_{end}.csv" for site in stations}
    missing = {site: path for site, path in paths.items() if not path.exists()}
    if not missing:
        print(f"Cached {start} to {end}", flush=True)
        return
    readings, _ = waterdata.get_continuous(
        monitoring_location_id=[f"USGS-{site}" for site in missing], parameter_code="00065",
        time=f"{start}T00:00:00Z/{end}T23:59:59Z",
        properties=["monitoring_location_id", "time", "value"],
    )
    for site, path in missing.items():
        stage = readings.loc[readings.monitoring_location_id.eq(f"USGS-{site}"), ["time", "value"]]
        stage = stage.drop_duplicates()
        if stage.empty or stage.time.duplicated().any():
            raise ValueError(f"{site} {start} to {end} has no readings or conflicting readings at the same time")
        stage = stage.sort_values("time").rename(columns={"time": "observation_time", "value": "stage_ft"})
        stage["station"] = site
        temporary = path.with_suffix(".csv.partial")
        stage.to_csv(temporary, index=False)
        temporary.replace(path)
        print(f"{path.name}: {len(stage)} readings", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--window", action="append", required=True, type=date_window,
                        help="Inclusive dates in YYYY-MM-DD/YYYY-MM-DD format. Repeat for each window.")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--station", action="append", help="USGS station ID, repeatable. Defaults to all eight gauges.")
    args = parser.parse_args()
    stations = tuple(dict.fromkeys(args.station or (STATION, *UPSTREAM_STATIONS)))
    if any(len(station) != 8 or not station.isascii() or not station.isdigit() for station in stations):
        parser.error("Station IDs must be eight digits")
    args.out.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=2) as executor:
        work = [executor.submit(fetch_window, args.out, start, end, stations) for start, end in dict.fromkeys(args.window)]
        for pending in work:
            pending.result()


if __name__ == "__main__":
    main()
