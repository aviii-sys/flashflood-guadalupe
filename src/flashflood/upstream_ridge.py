"""Chronological comparison of local and local-plus-upstream stage ridge forecasts."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import data, events, folds, leadtime, models
from .observation_replay import DEFAULT_STALE_AFTER_MINUTES, STATION, ordered_observations
from .radar_rainfall import RAIN_COLUMNS, RAIN_HISTORY_COLUMNS, RAIN_HISTORY_HOURS, RAIN_ZONES, rain_features_for_folds

UPSTREAM_STATIONS = ("08165300", "08165500", "08166000", "08166140", "08166200", "08166250", "08167000")
FOLD_TIMES = ("train_start", "train_end", "val_start", "val_end", "test_start", "test_end")
MODEL_NAMES = ("ridge_local", "ridge_upstream")
WARNING_MODEL_NAMES = ("logit_local", "logit_upstream")
RAIN_MODEL_NAMES = ("ridge_local", "ridge_rain", "ridge_rain_upstream")
RAIN_WARNING_MODEL_NAMES = ("logit_local", "logit_rain", "logit_rain_upstream")
MIN_MATCHED_RADAR_COVERAGE = 0.8
WARNING_HORIZON = "1h"
RISE_FT = 4.0
RISE_HOURS = 3
MATCH_TOLERANCE_STEPS = 4
USGS_MISSING_STAGE_FT = -999999.0
WARNING_THRESHOLDS = (*(value / 100 for value in range(5, 100, 5)), np.inf)
RIDGE_RISE_THRESHOLDS_FT = (RISE_FT, 4.5, 5.0, 6.0, 8.0, 10.0, 12.0, 16.0, 20.0, np.inf)
LOWER_RIDGE_RISE_THRESHOLDS_FT = (1.0, 1.5, 2.0, 2.5, 3.0, 3.5, *RIDGE_RISE_THRESHOLDS_FT)


@dataclass
class RidgeComparison:
    forecasts: pd.DataFrame
    event_leads: pd.DataFrame
    warning_summary: pd.DataFrame
    forecast_metrics: pd.DataFrame
    head_event_leads: pd.DataFrame | None = None
    head_warning_summary: pd.DataFrame | None = None
    head_calibration: pd.DataFrame | None = None
    rain_coverage: pd.DataFrame | None = None
    calibrated_event_leads: pd.DataFrame | None = None
    calibrated_warning_summary: pd.DataFrame | None = None
    ridge_threshold_calibration: pd.DataFrame | None = None


def _grid_arrivals(observations: pd.DataFrame, delay: int | None, floor_ft: float) -> pd.DataFrame:
    arrivals = ordered_observations(observations, delay, floor_ft=floor_ft)
    for column in ("observation_time", "available_time"):
        arrivals[column] = arrivals[column].astype("datetime64[ns, UTC]")
    on_grid = arrivals.observation_time.dt.floor(data.STEP).eq(arrivals.observation_time)
    return arrivals.loc[on_grid].drop_duplicates(["observation_time", "available_time"])


def _stage_by_observation_time(arrivals: pd.DataFrame) -> pd.Series:
    return arrivals.drop_duplicates("observation_time", keep="last").set_index("observation_time").stage_ft


def _known_lag(arrivals: pd.DataFrame, index: pd.DatetimeIndex, steps: int) -> pd.Series:
    """Stage stamped t - lag, using only the latest version received by t."""
    lag = steps * data.STEP
    received = arrivals.available_time <= arrivals.observation_time + lag
    stage = _stage_by_observation_time(arrivals.loc[received])
    return pd.Series(stage.reindex(index - lag).to_numpy(), index=index)


def _latest_stage(arrivals: pd.DataFrame, index: pd.DatetimeIndex, stale_after: int) -> pd.DataFrame:
    newest = arrivals.loc[arrivals.observation_time.eq(arrivals.observation_time.cummax())]
    recent = pd.merge_asof(
        pd.DataFrame({"issue_time": index.as_unit("ns")}), newest, left_on="issue_time", right_on="available_time",
    ).set_index("issue_time")
    age = (index - recent.observation_time) / pd.Timedelta(minutes=1)
    recent["input_quality"] = np.select([age.isna(), age.gt(stale_after)], ["unavailable", "stale"], default="ok")
    recent["stage_ft"] = recent.stage_ft.where(recent.input_quality.eq("ok"))
    recent["age_minutes"] = age.where(recent.stage_ft.notna())
    return recent


def _upstream_features(arrivals: pd.DataFrame, index: pd.DatetimeIndex, stale_after: int) -> pd.DataFrame:
    recent = _latest_stage(arrivals, index, stale_after)
    offsets = (4, 12, 24, 36, 48, 60, 72, 84, 96)
    lagged = pd.DataFrame({step: _known_lag(arrivals, index, step) for step in offsets})
    features = pd.DataFrame({
        "age_minutes": recent.age_minutes,
        "change_from_1h_ft": recent.stage_ft - lagged[4],
        "change_from_3h_ft": recent.stage_ft - lagged[12],
        "above_sampled_24h_min_ft": recent.stage_ft - lagged.min(axis=1),
    })
    for hours in (6, 12, 18, 21):
        features[f"rise_3h_ending_{hours}h_ago_ft"] = lagged[hours * 4] - lagged[(hours + 3) * 4]
    return features


def _linear_inputs(features: pd.DataFrame) -> np.ndarray:
    # Encode missing channels explicitly and leave the scaler to the per-fold model fit.
    return np.column_stack((features.fillna(0).to_numpy(dtype=np.float32), features.isna().to_numpy()))


def _fold_spec(spec: pd.DataFrame) -> pd.DataFrame:
    if spec.empty or not {"fold", *FOLD_TIMES}.issubset(spec):
        raise ValueError("Fold specification needs a fold ID and train, validation and test boundaries")
    spec = spec[["fold", *FOLD_TIMES]].copy()
    for column in FOLD_TIMES:
        spec[column] = pd.to_datetime(spec[column], utc=True, format="mixed").astype("datetime64[ns, UTC]")
    if spec.isna().any().any() or spec.fold.duplicated().any():
        raise ValueError("Fold boundaries must be present and fold IDs must be unique")
    for row in spec.itertuples(index=False):
        if any(getattr(row, f"{part}_start") > getattr(row, f"{part}_end") for part in ("train", "val", "test")):
            raise ValueError(f"Fold {row.fold} has a reversed interval")
        if min(row.val_start - row.train_end, row.test_start - row.val_end) < folds.EMBARGO:
            raise ValueError(f"Fold {row.fold} needs a {folds.EMBARGO} embargo between intervals")
    spec = spec.sort_values("test_start")
    if (spec.test_end.shift() >= spec.test_start).any():
        raise ValueError("Held-out fold blocks cannot overlap")
    return spec


def _fit_models(inputs: dict[str, np.ndarray], train, val, train_change, val_change):
    local = inputs["ridge_local"]
    fits = [models.fit_ridge(local[train], train_change[train], alpha) for alpha in models.RIDGE_ALPHAS]
    best = min(range(len(fits)), key=lambda i: models.rmse(fits[i].predict(local[val]), val_change[val]))
    alpha = models.RIDGE_ALPHAS[best]
    estimators = {"ridge_local": fits[best]}
    for name, features in inputs.items():
        if name != "ridge_local":
            estimators[name] = models.fit_ridge(features[train], train_change[train], alpha)
    return alpha, estimators


def _training_regions(index: pd.DatetimeIndex, windows: list[tuple[pd.Timestamp, pd.Timestamp]] | None) -> np.ndarray:
    regions = np.ones(len(index), dtype=int)
    if windows is None:
        return regions
    regions.fill(0)
    for number, (first, last) in enumerate(windows, 1):
        start, end = pd.to_datetime([first, last], utc=True)
        if pd.isna(start) or pd.isna(end) or end < start:
            raise ValueError("Training windows must have valid chronological UTC bounds")
        rows = (index >= start) & (index <= end)
        if regions[rows].any():
            raise ValueError("Training windows cannot overlap")
        regions[rows] = number
    return regions


def _score_warning(raw: np.ndarray, stage: pd.Series, observed_events: pd.DataFrame,
                   issue_available: np.ndarray, block: np.ndarray) -> tuple[pd.DataFrame, dict]:
    """Score alarms after issuance, retaining missing-outcome episodes separately."""
    steps = data.HORIZONS[WARNING_HORIZON]
    offset = np.flatnonzero(block)[0]
    block_end = np.flatnonzero(block)[-1]
    actual_rise = events.rise_series(stage, RISE_HOURS)
    scorable_time = actual_rise.shift(-steps).to_numpy()[block]
    exposure = int(np.count_nonzero(np.isfinite(scorable_time) & issue_available))
    years = exposure * data.STEP / pd.Timedelta(days=365.25)
    a0, a1 = events.alarm_episodes(events.alarm_state(raw))
    a0, a1 = a0 + offset, a1 + offset
    matched, count, unmatched = events.match(
        observed_events, a0, a1, steps, MATCH_TOLERANCE_STEPS, include_alarm_start=True,
    )
    scored = np.array([
        lo >= 0 and hi < len(stage) and actual_rise.iloc[lo:hi + 1].notna().all()
        for lo, hi in zip(a0 + steps - MATCH_TOLERANCE_STEPS, a1 + steps + MATCH_TOLERANCE_STEPS)
    ], dtype=bool)
    _, _, false = events.match(observed_events, a0[scored], a1[scored], steps, MATCH_TOLERANCE_STEPS)
    matched = matched.loc[(matched.i0 >= offset) & (matched.i1 <= block_end)]
    return matched, {
        **leadtime.summarize(matched), "alarm_episodes": count, "false_alarm_episodes": false,
        "unscorable_unmatched_episodes": unmatched - false, "scorable_issue_times": exposure,
        "false_alarms_per_year": false / years if years else np.nan,
    }


def _select_warning_threshold(scores: np.ndarray, stage: pd.Series, observed_events: pd.DataFrame,
                              available: np.ndarray, validation: np.ndarray, cap: int, *, onset: bool = False) -> dict:
    """Select a threshold from validation only, under the same false-alarm cap for both heads."""
    best_key = None
    for threshold in WARNING_THRESHOLDS:
        raw = available & (scores >= threshold)
        matched, summary = _score_warning(raw, stage, observed_events, available, validation)
        false = summary["false_alarm_episodes"]
        if false > cap or (onset and summary["unscorable_unmatched_episodes"]):
            continue
        if onset:
            aligned = _target_aligned_alarm_times(raw, stage, matched, validation, onset=True)
            lead = (pd.to_datetime(matched.t0, utc=True) - aligned) / pd.Timedelta(minutes=1)
            summary["valid_onset_hits"] = int(lead.gt(0).sum())
            summary["valid_onset_hits_ge_30min"] = int(lead.ge(30).sum())
            key = (summary["valid_onset_hits_ge_30min"], summary["valid_onset_hits"], -false, threshold)
        else:
            key = (summary["hits_with_lead_ge_30min"], summary["early_hits"], -false, threshold)
        if best_key is None or key > best_key:
            best_key = key
            chosen = {"threshold": threshold, "false_alarm_cap": cap, **summary}
    # The infinite threshold emits zero alarms and is always feasible.
    return chosen


def _direct_warning_scores(
    features: np.ndarray, labels: np.ndarray, fit_rows: np.ndarray, predict_rows: np.ndarray,
) -> np.ndarray:
    labels = labels[fit_rows]
    if not labels.any() or labels.all():
        raise ValueError("The direct warning head needs both rapid-rise and ordinary training rows")
    classifier = models.fit_logit(features[fit_rows], labels, c=1.0, class_weight="balanced")
    scores = np.full(len(fit_rows), np.nan)
    scores[predict_rows] = classifier.predict_proba(features[predict_rows])[:, 1]
    return scores


def _target_aligned_alarm_times(raw: np.ndarray, stage: pd.Series, matched: pd.DataFrame,
                                issue_block: np.ndarray, *, onset: bool = False) -> pd.DatetimeIndex:
    """Find the first raw flag that verifies against its forecast target."""
    issues = np.flatnonzero(issue_block)[raw]
    targets = issues + data.HORIZONS[WARNING_HORIZON]
    inside = targets < len(stage)
    issues, targets = issues[inside], targets[inside]
    if onset:
        complete = _complete_onset_windows(stage)[issues]
        targets, issues = targets[complete], issues[complete]
    else:
        observed_rise = events.rise_series(stage, RISE_HOURS).ge(RISE_FT).to_numpy()[targets]
        targets, issues = targets[observed_rise], issues[observed_rise]
    times = []
    for event in matched.itertuples():
        inside = (issues < event.i0) if onset else (targets <= event.i1)
        candidates = issues[(targets >= event.i0) & inside]
        times.append(stage.index[candidates[0]] if len(candidates) else pd.NaT)
    return pd.DatetimeIndex(times, tz="UTC")


def _complete_onset_windows(stage: pd.Series) -> np.ndarray:
    steps = data.HORIZONS[WARNING_HORIZON]
    observed = events.rise_series(stage, RISE_HOURS).notna()
    return observed.rolling(steps + 1).sum().shift(-steps).eq(steps + 1).to_numpy()


def _onset_labels(stage: pd.Series) -> tuple[np.ndarray, np.ndarray]:
    """Label the four issue times before an event when the next hour is observable."""
    steps = data.HORIZONS[WARNING_HORIZON]
    labels = np.zeros(len(stage), dtype=bool)
    for start in events.rapid_rise_events(stage, RISE_FT).i0:
        labels[max(0, start - steps):start] = True
    return labels, _complete_onset_windows(stage)


def _calibrate_ridge_thresholds(
    rises: dict[str, np.ndarray], stage: pd.Series, available: np.ndarray, validation: np.ndarray,
    *, lower_thresholds: bool = False,
) -> tuple[dict[str, float], list[dict]]:
    """Use only validation warnings to select thresholds under a common episode budget."""
    observed = events.rapid_rise_events(stage, RISE_FT)
    _, baseline = _score_warning(available & (rises["ridge_local"] >= RISE_FT), stage, observed, available, validation)
    if not baseline["scorable_issue_times"]:
        raise ValueError("Ridge threshold calibration requires observed validation outcomes")
    cap = baseline["false_alarm_episodes"]
    thresholds = {}
    diagnostics = []
    grid = LOWER_RIDGE_RISE_THRESHOLDS_FT if lower_thresholds else RIDGE_RISE_THRESHOLDS_FT
    for model, scores in rises.items():
        candidates = (RISE_FT,) if model == "ridge_local" else grid
        rows = []
        for threshold in candidates:
            raw = available & (scores >= threshold)
            matched, counts = _score_warning(raw, stage, observed, available, validation)
            aligned = _target_aligned_alarm_times(raw, stage, matched, validation)
            lead = (pd.to_datetime(matched.t0, utc=True) - aligned) / pd.Timedelta(minutes=1)
            rows.append({
                "model": model, "threshold_ft": threshold, "false_alarm_cap": cap,
                **counts, "valid_target_early_hits": int(lead.gt(0).sum()),
                "valid_target_hits_ge_30min": int(lead.ge(30).sum()),
                "within_cap": counts["false_alarm_episodes"] <= cap and counts["unscorable_unmatched_episodes"] == 0,
            })
            if lower_thresholds:
                rows[-1]["valid_target_hits"] = int(lead.notna().sum())
        # The fixed local-stage rule sets the cap. Infinity is always available to challengers.
        selected = rows[0] if model == "ridge_local" else max(
            (row for row in rows if row["within_cap"]),
            key=lambda row: (row["valid_target_hits_ge_30min"], row["valid_target_early_hits"],
                             row["valid_target_hits"] if lower_thresholds else 0,
                             -row["false_alarm_episodes"], row["threshold_ft"]),
        )
        thresholds[model] = selected["threshold_ft"]
        diagnostics.extend({**row, "selected": row is selected} for row in rows)
    return thresholds, diagnostics


def _warning_comparison(
    predictions: pd.DataFrame, stage: pd.Series, observed_events: pd.DataFrame, test: np.ndarray, fold,
    *, direct: bool = False, radar: bool = False, rise_thresholds: dict[str, float] | None = None,
    model_names: tuple[str, ...] | None = None, onset_models: tuple[str, ...] = (),
    target_alignment: bool = False,
) -> tuple[pd.DataFrame, list[dict]]:
    """Match issued alarms against observed events, and count unmatched episodes with known outcomes."""
    index = stage.index
    available = predictions.alarm_input_available.to_numpy()
    aligned_warnings = radar or bool(onset_models) or target_alignment
    paired = pd.DataFrame()
    summary = []
    if model_names is not None:
        names = model_names
    elif radar:
        names = RAIN_WARNING_MODEL_NAMES if direct else RAIN_MODEL_NAMES
    else:
        names = WARNING_MODEL_NAMES if direct else MODEL_NAMES
    local_name = names[0]
    for model in names:
        if direct:
            raw = predictions[f"{model}_alarm"].to_numpy()
        else:
            threshold = rise_thresholds[model] if rise_thresholds is not None else RISE_FT
            raw = predictions[f"{model}_stage_ft"].sub(predictions.alarm_reference_stage_ft).ge(threshold).to_numpy()
        raw = available & raw
        matched, counts = _score_warning(raw, stage, observed_events, available, test)
        if model == local_name:
            paired = pd.DataFrame({
                "fold": fold, "event_start": pd.to_datetime(matched.t0, utc=True),
                "event_end": pd.to_datetime(matched.t1, utc=True),
            })
        alarm_times = pd.Series(index, index=np.arange(len(index))).reindex(matched.alarm_start_i)
        paired[f"{model}_alarm_time"] = alarm_times.array
        paired[f"{model}_status"] = matched.status
        paired[f"{model}_lead_minutes"] = (paired.event_start - paired[f"{model}_alarm_time"]) / pd.Timedelta(minutes=1)
        if aligned_warnings:
            target_aligned = _target_aligned_alarm_times(raw, stage, matched, test, onset=model in onset_models)
            paired[f"{model}_target_aligned_alarm_time"] = target_aligned
            aligned_lead = (paired.event_start - target_aligned) / pd.Timedelta(minutes=1)
            paired[f"{model}_target_aligned_lead_minutes"] = aligned_lead
            counts["target_aligned_hits_with_lead_ge_30min"] = int(aligned_lead.ge(30).sum())
        summary.append({"fold": fold, "model": model, "horizon": WARNING_HORIZON, **counts})
    for model in names[1:]:
        prefix = f"{model}_" if aligned_warnings else ""
        extra = paired[f"{model}_lead_minutes"] - paired[f"{local_name}_lead_minutes"]
        paired[f"{prefix}extra_lead_minutes"] = extra
        paired[f"{prefix}gained_30_minutes"] = paired[f"{model}_status"].eq("early") & extra.ge(30)
        paired[f"{prefix}newly_detected"] = paired[f"{local_name}_status"].eq("miss") & paired[f"{model}_status"].ne("miss")
        if aligned_warnings:
            valid_lead = paired[f"{model}_target_aligned_lead_minutes"]
            baseline_lead = paired[f"{local_name}_target_aligned_lead_minutes"]
            valid_extra = valid_lead - baseline_lead
            paired[f"{model}_target_aligned_extra_lead_minutes"] = valid_extra
            paired[f"{model}_target_aligned_gained_30_minutes"] = valid_lead.gt(0) & valid_extra.ge(30)
            if onset_models or target_alignment:
                paired[f"{model}_target_aligned_newly_detected"] = valid_lead.notna() & baseline_lead.isna()
    return paired, summary


def run_comparison(
    local_observations: pd.DataFrame,
    upstream_observations: dict[str, pd.DataFrame],
    spec: pd.DataFrame,
    *,
    simulated_delay_minutes: int | None = None,
    stale_after_minutes: int = DEFAULT_STALE_AFTER_MINUTES,
    direct_warning: bool = False,
    onset_warning: bool = False,
    radar_observations: pd.DataFrame | None = None,
    radar_history: bool = False,
    radar_training_backfill_delay_minutes: int | None = None,
    training_windows: list[tuple[pd.Timestamp, pd.Timestamp]] | None = None,
    calibrate_ridge_warning: bool = False,
    lower_ridge_thresholds: bool = False,
) -> RidgeComparison:
    """Fit matched ridge models and issue all horizons on each held-out 15-minute grid."""
    if STATION in upstream_observations:
        raise ValueError("Upstream stations must be distinct from the target gauge")
    if not upstream_observations and radar_observations is None:
        raise ValueError("Provide radar observations or at least one upstream station")
    if stale_after_minutes < 0:
        raise ValueError("Stale threshold must be non-negative")
    if radar_training_backfill_delay_minutes is not None and radar_observations is None:
        raise ValueError("Radar training backfill delay requires radar observations")
    if radar_history and radar_observations is None:
        raise ValueError("Rainfall history requires radar observations")
    if direct_warning and onset_warning:
        raise ValueError("Choose either target-time or onset logistic warnings")
    fit_warning = direct_warning or onset_warning
    calibrate_ridge_warning = calibrate_ridge_warning or lower_ridge_thresholds
    spec = _fold_spec(spec)
    delay = simulated_delay_minutes
    local = _grid_arrivals(local_observations, delay, data.FLOOR_FT)
    first = spec.train_start.min().ceil(data.STEP)
    last = spec.test_end.max().floor(data.STEP) + max(data.HORIZONS.values()) * data.STEP
    index = pd.date_range(first, last, freq=data.STEP)
    training_regions = _training_regions(index, training_windows)
    training_covered = training_regions > 0
    recent = _latest_stage(local, index, stale_after_minutes)
    anchor = recent.stage_ft.to_numpy()
    usable = np.isfinite(anchor)
    local_features = recent[["stage_ft", "age_minutes"]].assign(**{
        f"change_from_{name}": recent.stage_ft - _known_lag(local, index, steps)
        for name, steps in data.LAGS.items()
    })
    upstream_features = {}
    for station, observations in sorted(upstream_observations.items()):
        # The Spring Branch dry-channel floor does not apply to upstream gauge datums.
        arrivals = _grid_arrivals(observations, delay, floor_ft=USGS_MISSING_STAGE_FT)
        upstream_features[station] = _upstream_features(arrivals, index, stale_after_minutes)
    upstream_usable = pd.DataFrame({s: x.notna().any(axis=1) for s, x in upstream_features.items()}, index=index)
    x_local = _linear_inputs(local_features)
    upstream_inputs = [_linear_inputs(x) for x in upstream_features.values()]
    radar = radar_observations is not None
    if radar:
        training = np.zeros(len(index), dtype=bool)
        evaluation = np.zeros(len(index), dtype=bool)
        for row in spec.itertuples(index=False):
            train, val, test = folds.fold_masks(index, row)
            training |= train & training_covered
            evaluation |= val | test
        rainfall = rain_features_for_folds(
            radar_observations, index, training & ~evaluation, radar_training_backfill_delay_minutes,
            include_history=radar_history,
        )
        rain_input = _linear_inputs(rainfall[[*RAIN_COLUMNS, "rain_age_minutes"]])
        x_rain = np.column_stack([x_local, rain_input])
        inputs = {"ridge_local": x_local, "ridge_rain": x_rain}
        if upstream_inputs:
            inputs["ridge_rain_upstream"] = np.column_stack([x_rain, *upstream_inputs])
        if radar_history:
            inputs["ridge_rain_history"] = np.column_stack([x_rain, _linear_inputs(rainfall[list(RAIN_HISTORY_COLUMNS)])])
    else:
        inputs = {"ridge_local": x_local, "ridge_upstream": np.column_stack([x_local, *upstream_inputs])}
    model_names = tuple(inputs)
    warning_prefix = "logit_onset_" if onset_warning else "logit_"
    warning_names = tuple(warning_prefix + name.removeprefix("ridge_") for name in model_names)
    stage = _stage_by_observation_time(local).reindex(index)
    warning_ref_steps = RISE_HOURS * data.LAGS["1h"] - data.HORIZONS[WARNING_HORIZON]
    alarm_reference = _known_lag(local, index, warning_ref_steps)
    observed_events = events.rapid_rise_events(stage, RISE_FT)

    forecasts, leads, warning_summary, forecast_metrics = [], [], [], []
    head_leads, head_summary, head_calibration = [], [], []
    calibrated_leads, calibrated_summary, threshold_calibration = [], [], []
    rain_coverage = []
    for row in spec.itertuples(index=False):
        train, val, test = folds.fold_masks(index, row)
        train &= training_covered
        issue = test & usable
        if not issue.any():
            raise ValueError(f"Fold {row.fold} has no usable held-out local stage")
        if upstream_inputs and not upstream_usable.loc[train].any().any():
            raise ValueError(f"Fold {row.fold} has no usable upstream training history")
        if radar:
            for part, block in (("train", train), ("validation", val), ("test", test)):
                qualities = rainfall.loc[block & usable, "rain_input_quality"]
                coverage = qualities.eq("ok").mean() if len(qualities) else 0.0
                if coverage < MIN_MATCHED_RADAR_COVERAGE:
                    raise ValueError(f"Fold {row.fold} {part} radar coverage {coverage:.1%} is below {MIN_MATCHED_RADAR_COVERAGE:.0%}")
                assumed = rainfall.loc[block & usable, "rain_availability_source"].eq("training_delay_assumed")
                coverage_row = {"fold": row.fold, "partition": part, "local_issue_times": len(qualities),
                                "both_zones_usable": int(qualities.eq("ok").sum()), "radar_coverage": coverage,
                                "training_delay_assumed_issue_times": int(assumed.sum())}
                if radar_history:
                    for hours in RAIN_HISTORY_HOURS:
                        columns = [f"{zone}_{hours}h_mm" for zone in RAIN_ZONES]
                        complete = rainfall.loc[block & usable, columns].notna().all(axis=1)
                        if complete.mean() < MIN_MATCHED_RADAR_COVERAGE:
                            raise ValueError(f"Fold {row.fold} {part} {hours}h radar coverage {complete.mean():.1%} "
                                             f"is below {MIN_MATCHED_RADAR_COVERAGE:.0%}")
                        coverage_row[f"both_zones_{hours}h_usable"] = int(complete.sum())
                        coverage_row[f"radar_{hours}h_coverage"] = complete.mean()
                rain_coverage.append(coverage_row)
        train_stage = _stage_by_observation_time(local.loc[local.available_time <= row.train_end]).reindex(index)
        val_stage = _stage_by_observation_time(local.loc[local.available_time <= row.val_end]).reindex(index)
        for horizon, steps in data.HORIZONS.items():
            train_change = train_stage.shift(-steps).to_numpy() - anchor
            val_change = val_stage.shift(-steps).to_numpy() - anchor
            fit_rows, val_rows = train & np.isfinite(train_change), val & np.isfinite(val_change)
            if training_windows is not None:
                same_window = training_regions[:-steps] == training_regions[steps:]
                fit_rows &= np.r_[same_window, np.zeros(steps, dtype=bool)]
            if not fit_rows.any() or not val_rows.any():
                raise ValueError(f"Fold {row.fold} {horizon} needs local training and validation observations")
            alpha, estimators = _fit_models(inputs, fit_rows, val_rows, train_change, val_change)
            result = recent.loc[test, ["input_quality", "observation_time", "available_time", "availability_source"]].copy()
            if radar:
                result = result.join(rainfall.loc[test])
            result.insert(0, "fold", row.fold)
            result.insert(1, "station", STATION)
            result["target_time"] = index[test] + steps * data.STEP
            result["horizon"] = horizon
            result["ridge_alpha"] = alpha
            result["upstream_gauges_with_features"] = upstream_usable.loc[test].sum(axis=1)
            result["observed_target_stage_ft"] = stage.shift(-steps).loc[test]
            issued = usable[test]
            for model, estimator in estimators.items():
                column = f"{model}_stage_ft"
                result[column] = np.nan
                result.loc[issued, column] = anchor[issue] + estimator.predict(inputs[model][issue])
                scored = result[[column, "observed_target_stage_ft"]].dropna()
                forecast_metrics.append({
                    "fold": row.fold, "model": model, "horizon": horizon, "ridge_alpha": alpha,
                    "issue_times": len(result), "forecasts_issued": int(issued.sum()), "forecasts_scored": len(scored),
                    "rmse_ft": models.rmse(scored[column], scored.observed_target_stage_ft) if len(scored) else np.nan,
                })
            if horizon == WARNING_HORIZON:
                result["alarm_reference_stage_ft"] = alarm_reference.loc[test]
                result["alarm_input_available"] = result.alarm_reference_stage_ft.notna() & issued
                event_rows, summary_rows = _warning_comparison(
                    result, stage, observed_events, test, row.fold, radar=radar, model_names=model_names,
                )
                leads.append(event_rows)
                warning_summary.extend(summary_rows)
                if calibrate_ridge_warning:
                    available = usable & alarm_reference.notna().to_numpy()
                    val_issue = val & available
                    if not val_issue.any():
                        raise ValueError(f"Fold {row.fold} needs usable validation inputs to calibrate warnings")
                    reference = alarm_reference.to_numpy()[val_issue]
                    validation_rises = {}
                    for model, estimator in estimators.items():
                        rises = np.full(int(val.sum()), np.nan)
                        rises[available[val]] = anchor[val_issue] + estimator.predict(inputs[model][val_issue]) - reference
                        validation_rises[model] = rises
                    if lower_ridge_thresholds:
                        validation_rises["ridge_local_calibrated"] = validation_rises["ridge_local"]
                        result["ridge_local_calibrated_stage_ft"] = result["ridge_local_stage_ft"]
                    thresholds, candidates = _calibrate_ridge_thresholds(
                        validation_rises, val_stage, available[val], val, lower_thresholds=lower_ridge_thresholds,
                    )
                    threshold_calibration.extend({"fold": row.fold, **candidate} for candidate in candidates)
                    event_rows, summary_rows = _warning_comparison(
                        result, stage, observed_events, test, row.fold, radar=radar, rise_thresholds=thresholds,
                        model_names=tuple(thresholds), target_alignment=lower_ridge_thresholds,
                    )
                    calibrated_leads.append(event_rows)
                    held_out_cap = summary_rows[0]["false_alarm_episodes"]
                    calibrated_summary.extend({
                        **counts, "threshold_ft": thresholds[counts["model"]],
                        "local_false_alarm_episodes": held_out_cap,
                        "within_local_false_alarm_cap": counts["false_alarm_episodes"] <= held_out_cap,
                    } for counts in summary_rows)
                if fit_warning:
                    available = usable & alarm_reference.notna().to_numpy()
                    val_events = events.rapid_rise_events(val_stage, RISE_FT)
                    val_issue = val & available
                    if not val_issue.any():
                        raise ValueError(f"Fold {row.fold} needs usable validation inputs to calibrate warnings")
                    val_alarm = np.zeros(len(index), dtype=bool)
                    val_forecast = anchor[val_issue] + estimators["ridge_local"].predict(x_local[val_issue])
                    val_alarm[val_issue] = val_forecast - alarm_reference.to_numpy()[val_issue] >= RISE_FT
                    _, baseline = _score_warning(val_alarm[val], val_stage, val_events, available[val], val)
                    if not baseline["scorable_issue_times"]:
                        raise ValueError(f"Fold {row.fold} needs observed validation outcomes to calibrate warnings")
                    if onset_warning:
                        labels, observed_labels = _onset_labels(train_stage)
                    else:
                        train_rise = events.rise_series(train_stage, RISE_HOURS).shift(-steps).to_numpy()
                        labels, observed_labels = train_rise >= RISE_FT, np.isfinite(train_rise)
                    train_alarm = train & available & observed_labels
                    if training_windows is not None:
                        train_alarm &= np.r_[same_window, np.zeros(steps, dtype=bool)]
                    for model, features in zip(warning_names, inputs.values(), strict=True):
                        scores = _direct_warning_scores(features, labels, train_alarm, (val | test) & available)
                        calibration = _select_warning_threshold(
                            scores[val], val_stage, val_events, available[val], val, baseline["false_alarm_episodes"],
                            onset=onset_warning,
                        )
                        result[f"{model}_score"] = scores[test]
                        result[f"{model}_alarm"] = scores[test] >= calibration["threshold"]
                        head_calibration.append({"fold": row.fold, "model": model, **calibration})
                    comparison_names = warning_names
                    if onset_warning:
                        result["ridge_local_alarm"] = result.ridge_local_stage_ft.sub(
                            result.alarm_reference_stage_ft,
                        ).ge(RISE_FT) & result.alarm_input_available
                        comparison_names = ("ridge_local", *warning_names)
                    event_rows, summary_rows = _warning_comparison(
                        result, stage, observed_events, test, row.fold, direct=True, radar=radar,
                        model_names=comparison_names, onset_models=warning_names if onset_warning else (),
                    )
                    if onset_warning:
                        held_out_cap = summary_rows[0]["false_alarm_episodes"]
                        for counts in summary_rows:
                            counts["local_false_alarm_episodes"] = held_out_cap
                            counts["within_local_false_alarm_cap"] = counts["false_alarm_episodes"] <= held_out_cap
                    head_leads.append(event_rows)
                    head_summary.extend(summary_rows)
            forecasts.append(result.reset_index())
    return RidgeComparison(
        pd.concat(forecasts, ignore_index=True).sort_values(["issue_time", "target_time"], ignore_index=True),
        pd.concat(leads, ignore_index=True), pd.DataFrame(warning_summary), pd.DataFrame(forecast_metrics),
        pd.concat(head_leads, ignore_index=True) if fit_warning else None,
        pd.DataFrame(head_summary) if fit_warning else None,
        pd.DataFrame(head_calibration) if fit_warning else None,
        pd.DataFrame(rain_coverage) if radar else None,
        pd.concat(calibrated_leads, ignore_index=True) if calibrate_ridge_warning else None,
        pd.DataFrame(calibrated_summary) if calibrate_ridge_warning else None,
        pd.DataFrame(threshold_calibration) if calibrate_ridge_warning else None,
    )
