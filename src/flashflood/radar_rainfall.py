"""Receipt-aware features for basin averages of MRMS radar rainfall."""

import numpy as np
import pandas as pd

RAIN_ZONES = ("above_comfort", "comfort_to_spring_branch")
RAIN_COLUMNS = tuple(f"{zone}_mm" for zone in RAIN_ZONES)
RAIN_HISTORY_HOURS = (3, 6)
RAIN_HISTORY_COLUMNS = tuple(f"{zone}_{hours}h_mm" for hours in RAIN_HISTORY_HOURS for zone in RAIN_ZONES)
MIN_RADAR_COVERAGE = 0.85
RADAR_STALE_GRACE_MINUTES = 15
BACKFILL_AGE = pd.Timedelta(days=1)


def radar_arrivals(observations: pd.DataFrame) -> pd.DataFrame:
    """Validate archived valid/receipt times and rainfall, then sort by receipt time."""
    columns = ["observation_time", "available_time", *RAIN_COLUMNS]
    if not set(columns).issubset(observations):
        raise ValueError(f"Radar CSV needs columns: {', '.join(columns)}")
    rain = observations[columns].copy()
    for column in columns[:2]:
        rain[column] = pd.to_datetime(rain[column], utc=True, format="mixed").astype("datetime64[ns, UTC]")
    for zone, column in zip(RAIN_ZONES, RAIN_COLUMNS, strict=True):
        rain[column] = pd.to_numeric(rain[column], errors="raise")
        if (~np.isfinite(rain[column].dropna()) | rain[column].dropna().lt(0)).any():
            raise ValueError(f"{column} must be finite non-negative rainfall in mm or missing")
        coverage = f"{zone}_coverage"
        if coverage in observations:
            rain[column] = rain[column].where(pd.to_numeric(observations[coverage]).ge(MIN_RADAR_COVERAGE))
    known = rain[list(RAIN_COLUMNS)].notna().any(axis=1)
    if rain.loc[known, columns[:2]].isna().any().any():
        raise ValueError("Valid rainfall requires both the observation and archive availability timestamps")
    if rain.available_time.lt(rain.observation_time).any():
        raise ValueError("Radar availability cannot precede the end of its rainfall accumulation")
    return rain.dropna(subset=columns[:2]).sort_values("available_time", kind="stable")


def radar_accumulation_minutes(observations: pd.DataFrame) -> int:
    """Older radar CSVs used the one-hour product and lacked duration metadata."""
    if "accumulation_minutes" not in observations:
        return 60
    durations = pd.to_numeric(observations.accumulation_minutes, errors="raise").fillna(60).unique()
    if len(durations) != 1 or durations[0] not in (15, 60):
        raise ValueError("Radar CSV must contain a single accumulation duration of 15 or 60 minutes")
    return int(durations[0])


def _add_hourly_totals(rain: pd.DataFrame, arrivals: pd.DataFrame) -> None:
    """Sum consecutive non-overlapping frames selected as of each issue time."""
    if not arrivals.observation_time.dt.floor("h").eq(arrivals.observation_time).all():
        raise ValueError("Rainfall history requires one-hour radar frames ending on the UTC hour")
    hourly = [rain[list(RAIN_COLUMNS)]]
    for lag in range(1, max(RAIN_HISTORY_HOURS)):
        expected = pd.DataFrame({
            "issue_time": rain.index,
            "observation_time": (rain.rain_observation_time - pd.Timedelta(hours=lag)).array,
        })
        known = pd.merge_asof(
            expected, arrivals, by="observation_time", left_on="issue_time", right_on="available_time",
        ).set_index("issue_time")
        hourly.append(known[list(RAIN_COLUMNS)])
    for hours in RAIN_HISTORY_HOURS:
        total = sum(hourly[:hours])
        rain[[f"{zone}_{hours}h_mm" for zone in RAIN_ZONES]] = total.to_numpy()


def rain_features(
    observations: pd.DataFrame, index: pd.DatetimeIndex, *, include_history: bool = False,
) -> pd.DataFrame:
    """Use the latest received frame, leaving missing and stale radar explicit."""
    duration = radar_accumulation_minutes(observations)
    if include_history and duration != 60:
        raise ValueError("Rainfall history requires the one-hour radar product")
    max_age = duration + RADAR_STALE_GRACE_MINUTES
    arrivals = radar_arrivals(observations)
    latest = arrivals.loc[arrivals.observation_time.eq(arrivals.observation_time.cummax())]
    recent = pd.merge_asof(
        pd.DataFrame({"issue_time": index.as_unit("ns")}), latest, left_on="issue_time", right_on="available_time",
    ).set_index("issue_time")
    age = (index - recent.observation_time) / pd.Timedelta(minutes=1)
    fresh = age.le(max_age)
    rain = recent[list(RAIN_COLUMNS)].where(fresh, np.nan)
    coverage = rain.notna().sum(axis=1)
    rain["rain_age_minutes"] = age.where(coverage.gt(0))
    rain["rain_observation_time"] = recent.observation_time
    rain["rain_available_time"] = recent.available_time
    rain["rain_input_quality"] = np.select(
        [age.isna(), ~fresh, coverage.eq(0), coverage.eq(1)],
        ["unavailable", "stale", "unavailable", "partial"], default="ok",
    )
    if include_history:
        _add_hourly_totals(rain, arrivals)
    return rain


def rain_features_for_folds(
    observations: pd.DataFrame, index: pd.DatetimeIndex, training_only: np.ndarray, backfill_delay_minutes: int | None,
    *, include_history: bool = False,
) -> pd.DataFrame:
    """Optionally reconstruct receipt times for backfilled training frames only."""
    archive = rain_features(observations, index, include_history=include_history)
    archive["rain_availability_source"] = "archive"
    if backfill_delay_minutes is None:
        return archive
    if backfill_delay_minutes < 0:
        raise ValueError("Radar training backfill delay must be non-negative")
    raw = radar_arrivals(observations)
    backfilled = (raw.available_time - raw.observation_time) >= BACKFILL_AGE
    if not backfilled.any():
        return archive
    historical = raw.loc[backfilled].copy()
    historical["available_time"] = historical.observation_time + pd.Timedelta(minutes=backfill_delay_minutes)
    historical["accumulation_minutes"] = radar_accumulation_minutes(observations)
    reconstructed = rain_features(historical, index, include_history=include_history)
    replace = training_only & archive.rain_input_quality.ne("ok") & reconstructed.rain_input_quality.eq("ok")
    archive.loc[replace, reconstructed.columns] = reconstructed.loc[replace]
    archive.loc[replace, "rain_availability_source"] = "training_delay_assumed"
    return archive
