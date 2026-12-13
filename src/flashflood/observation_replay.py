"""Replay local stage observations in receipt order with the persistence baseline."""

from pathlib import Path

import numpy as np
import pandas as pd

from . import data, models

STATION = "08167500"
DEFAULT_STALE_AFTER_MINUTES = 30


def load_observations(path: Path, station: str = STATION) -> pd.DataFrame:
    """Load a replay CSV or stage files written by scripts/fetch_usgs.py."""
    paths = sorted([*path.glob(f"iv_{station}_*.csv"), *path.glob(f"{station}_*.csv")]) if path.is_dir() else [path]
    if not paths:
        raise FileNotFoundError(f"No stage CSV files for {station} in {path}")

    frames = []
    for file in paths:
        frame = pd.read_csv(file, dtype={"station": str, "site_no": str})
        if "00065" in frame:
            # The fetch script writes the observation time as the first (index) column.
            frame = frame.rename(columns={frame.columns[0]: "observation_time",
                                          "00065": "stage_ft", "site_no": "station"})
        if not {"observation_time", "stage_ft"}.issubset(frame.columns):
            raise ValueError(f"{file} needs observation_time and stage_ft columns")
        if "station" in frame and not frame["station"].eq(station).all():
            raise ValueError(f"{file} contains a station other than {station} or has missing station IDs")
        frames.append(frame)
    return pd.concat(frames, ignore_index=True)


def ordered_observations(
    observations: pd.DataFrame, simulated_delay_minutes: int | None, *, floor_ft: float = data.FLOOR_FT,
) -> pd.DataFrame:
    if simulated_delay_minutes is not None and simulated_delay_minutes < 0:
        raise ValueError("Simulated delay must be non-negative")

    stage = pd.to_numeric(observations["stage_ft"], errors="coerce")
    valid = np.isfinite(stage) & stage.gt(floor_ft)
    arrivals = observations.loc[valid, ["observation_time"]].copy()
    arrivals["stage_ft"] = stage.loc[valid]
    arrivals["observation_time"] = pd.to_datetime(arrivals["observation_time"], utc=True, format="mixed")
    if arrivals["observation_time"].isna().any():
        raise ValueError("Valid stage readings must have an observation time")

    arrivals["available_time"] = pd.to_datetime(
        observations.get("available_time", pd.Series(pd.NaT, index=observations.index)).loc[valid],
        utc=True, format="mixed",
    )
    simulated = arrivals["available_time"].isna()
    if simulated.any():
        if simulated_delay_minutes is None:
            raise ValueError("Receipt times are missing. Supply an explicit simulated delay in minutes.")
        delay = pd.Timedelta(minutes=simulated_delay_minutes)
        arrivals.loc[simulated, "available_time"] = arrivals.loc[simulated, "observation_time"] + delay
    if (arrivals["available_time"] < arrivals["observation_time"]).any():
        raise ValueError("A reading's availability time cannot precede its observation time")
    arrivals["availability_source"] = np.where(simulated, "simulated", "recorded")
    return arrivals.sort_values("available_time", kind="stable")


def replay_persistence(
    observations: pd.DataFrame,
    start: str,
    end: str,
    *,
    simulated_delay_minutes: int | None = None,
    stale_after_minutes: int = DEFAULT_STALE_AFTER_MINUTES,
) -> pd.DataFrame:
    """Produce four rows per inclusive UTC issue time, independent of scoring data."""
    start_time = pd.to_datetime(start, utc=True)
    end_time = pd.to_datetime(end, utc=True)
    if any(pd.isna(t) or t != t.floor(data.STEP) for t in (start_time, end_time)):
        raise ValueError("Start and end must be on the UTC 15-minute grid")
    if end_time < start_time:
        raise ValueError("End must be at or after start")
    if stale_after_minutes < 0:
        raise ValueError("Stale threshold must be non-negative")

    stale_after = pd.Timedelta(minutes=stale_after_minutes)
    arrivals = iter(ordered_observations(observations, simulated_delay_minutes).itertuples(index=False))
    upcoming = next(arrivals, None)
    latest = None
    records = []
    no_change = models.persistence_change(1)[0]
    for issue_time in pd.date_range(start_time, end_time, freq=data.STEP):
        while upcoming is not None and upcoming.available_time <= issue_time:
            # An older sample can arrive late. A later receipt of the same sample is a revision.
            if latest is None or (upcoming.observation_time, upcoming.available_time) > (
                latest.observation_time, latest.available_time
            ):
                latest = upcoming
            upcoming = next(arrivals, None)

        quality = "unavailable"
        predicted_stage_ft = None
        if latest is not None:
            age = issue_time - latest.observation_time
            quality = "stale" if age > stale_after else "ok"
            if quality == "ok":
                predicted_stage_ft = latest.stage_ft + no_change

        for horizon, steps in data.HORIZONS.items():
            records.append({
                "station": STATION,
                "issue_time": issue_time,
                "target_time": issue_time + steps * data.STEP,
                "horizon": horizon,
                "predicted_stage_ft": predicted_stage_ft,
                "model": "persistence",
                "input_quality": quality,
                "input_observation_time": latest.observation_time if latest else None,
                "input_available_time": latest.available_time if latest else None,
                "availability_source": latest.availability_source if latest else None,
                "simulated_delay_minutes": (
                    simulated_delay_minutes if latest and latest.availability_source == "simulated" else None
                ),
            })
    return pd.DataFrame.from_records(records)
