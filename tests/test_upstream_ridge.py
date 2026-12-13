import numpy as np
import pandas as pd
import pytest

from flashflood import data, events, upstream_ridge
from flashflood.radar_rainfall import RAIN_COLUMNS


@pytest.fixture
def historical_fixture():
    index = pd.date_range("2000-01-01", periods=1000, freq=data.STEP, tz="UTC")
    stage = np.full(len(index), 4.0)
    for start in (55, 220, 450, 690, 820):
        stage[start:start + 16] += np.r_[np.arange(1.0, 9.0), np.arange(7.0, -1.0, -1.0)]
    upstream = pd.DataFrame({"observation_time": index, "available_time": index, "stage_ft": stage})
    local = upstream.assign(stage_ft=np.roll(stage, 8) - 2)
    spec = pd.DataFrame([dict(zip(
        ("fold", *upstream_ridge.FOLD_TIMES),
        (1, index[0], index[288], index[400], index[512], index[624], index[864]),
        strict=True,
    ))])
    return local, upstream, spec


def test_matched_models_issue_all_four_horizons(historical_fixture):
    local, upstream, spec = historical_fixture
    result = upstream_ridge.run_comparison(local, {"08167000": upstream}, spec)

    forecasts = result.forecasts
    assert forecasts.groupby("issue_time").size().eq(4).all()
    for horizon, steps in data.HORIZONS.items():
        rows = forecasts[forecasts.horizon.eq(horizon)]
        assert (rows.target_time - rows.issue_time).eq(steps * data.STEP).all()
    assert forecasts[["ridge_local_stage_ft", "ridge_upstream_stage_ft"]].notna().all().all()
    assert not forecasts.ridge_local_stage_ft.equals(forecasts.ridge_upstream_stage_ft)
    assert len(result.event_leads) == 2


def test_radar_comparison_uses_three_models_on_the_same_rows(historical_fixture):
    local, upstream, spec = historical_fixture
    weather = upstream.iloc[::4][["observation_time", "available_time"]].assign(**{
        RAIN_COLUMNS[0]: upstream.stage_ft.iloc[::4] - 4.0,
        RAIN_COLUMNS[1]: upstream.stage_ft.iloc[::4] - 4.0,
    })
    result = upstream_ridge.run_comparison(local, {"08167000": upstream}, spec, radar_observations=weather)

    forecast_columns = [f"{m}_stage_ft" for m in upstream_ridge.RAIN_MODEL_NAMES]
    assert set(result.forecast_metrics.model) == set(upstream_ridge.RAIN_MODEL_NAMES)
    assert result.forecast_metrics.groupby("horizon").forecasts_scored.nunique().eq(1).all()
    assert result.forecasts[forecast_columns].notna().all().all()
    assert result.rain_coverage.radar_coverage.eq(1.0).all()
    assert "ridge_rain_gained_30_minutes" in result.event_leads
    assert "ridge_rain_upstream_gained_30_minutes" in result.event_leads


def test_local_radar_only_comparison_leaves_upstream_out_of_both_rules(historical_fixture):
    local, _, spec = historical_fixture
    weather = local.iloc[::4][["observation_time", "available_time"]].assign(**dict.fromkeys(RAIN_COLUMNS, 0.0))
    result = upstream_ridge.run_comparison(
        local, {}, spec, radar_observations=weather, calibrate_ridge_warning=True,
    )

    assert set(result.forecast_metrics.model) == {"ridge_local", "ridge_rain"}
    assert set(result.calibrated_warning_summary.model) == {"ridge_local", "ridge_rain"}
    assert result.forecasts.upstream_gauges_with_features.eq(0).all()
    assert "ridge_rain_target_aligned_extra_lead_minutes" in result.event_leads


def test_rain_history_adds_one_matched_model_and_keeps_both_baselines(historical_fixture):
    local, upstream, spec = historical_fixture
    weather = local.iloc[::4][["observation_time", "available_time"]].assign(**{
        col: upstream.stage_ft.iloc[::4] - 4.0 for col in RAIN_COLUMNS
    })
    base = upstream_ridge.run_comparison(local, {}, spec, radar_observations=weather)
    result = upstream_ridge.run_comparison(
        local, {}, spec, radar_observations=weather, radar_history=True, calibrate_ridge_warning=True,
    )

    assert set(result.forecast_metrics.model) == {"ridge_local", "ridge_rain", "ridge_rain_history"}
    assert result.forecast_metrics.groupby("horizon").forecasts_scored.nunique().eq(1).all()
    assert result.forecasts.ridge_rain_history_stage_ft.notna().all()
    pd.testing.assert_frame_equal(base.forecasts, result.forecasts[base.forecasts.columns])
    assert result.rain_coverage.radar_6h_coverage.ge(0.8).all()
    assert "ridge_rain_history_target_aligned_gained_30_minutes" in result.calibrated_event_leads
    assert result.calibrated_warning_summary.model.eq("ridge_rain_history").any()


def test_radar_comparison_rejects_insufficient_training_coverage(historical_fixture):
    local, upstream, spec = historical_fixture
    weather = upstream.iloc[600::4][["observation_time", "available_time"]].assign(**dict.fromkeys(RAIN_COLUMNS, 0.0))
    with pytest.raises(ValueError, match="train radar coverage"):
        upstream_ridge.run_comparison(local, {"08167000": upstream}, spec, radar_observations=weather)


def test_radar_warning_audit_distinguishes_alarm_episode_from_matching_target():
    index = pd.date_range("2000-01-01", periods=64, freq=data.STEP, tz="UTC")
    stage = pd.Series(2.0, index=index)
    stage.iloc[28:] = 8.0
    test = np.arange(len(index)) >= 16
    predictions = pd.DataFrame({"alarm_reference_stage_ft": 2.0, "alarm_input_available": True}, index=index[test])
    for model in upstream_ridge.RAIN_MODEL_NAMES:
        predictions[f"{model}_stage_ft"] = 2.0
    predictions.loc[index[28], "ridge_local_stage_ft"] = 8.0
    predictions.loc[index[16:29], "ridge_rain_upstream_stage_ft"] = 8.0
    rows, _ = upstream_ridge._warning_comparison(
        predictions, stage, events.rapid_rise_events(stage, 4.0), test, 1, radar=True,
    )

    assert rows.ridge_rain_upstream_alarm_time.iloc[0] == index[16]
    assert rows.ridge_rain_upstream_target_aligned_alarm_time.iloc[0] == index[24]
    assert rows.ridge_rain_upstream_target_aligned_extra_lead_minutes.iloc[0] == 60


def test_late_upstream_revision_cannot_change_earlier_predictions(historical_fixture):
    local, upstream, spec = historical_fixture
    sample = upstream.iloc[[690]]
    received = sample.observation_time.iloc[0] + pd.Timedelta(hours=2)
    original = upstream_ridge.run_comparison(local, {"08167000": upstream}, spec).forecasts
    revision = sample.assign(available_time=received, stage_ft=99.0)
    updated = upstream_ridge.run_comparison(local, {"08167000": pd.concat([upstream, revision])}, spec).forecasts

    before_receipt = original.issue_time < received
    pd.testing.assert_frame_equal(original[before_receipt], updated[before_receipt])
    assert updated.ridge_local_stage_ft.equals(original.ridge_local_stage_ft)
    assert not updated.ridge_upstream_stage_ft.equals(original.ridge_upstream_stage_ft)


def test_missing_future_target_does_not_change_forecast_or_alarm_input(historical_fixture):
    local, upstream, spec = historical_fixture
    issue, target = local.observation_time.iloc[[690, 694]]
    original = upstream_ridge.run_comparison(local, {"08167000": upstream}, spec).forecasts
    local = local[local.observation_time != target]
    updated = upstream_ridge.run_comparison(local, {"08167000": upstream}, spec).forecasts

    at_issue_and_horizon = original.issue_time.eq(issue) & original.horizon.eq("1h")
    assert updated.loc[at_issue_and_horizon, "observed_target_stage_ft"].isna().all()
    columns = ["ridge_local_stage_ft", "ridge_upstream_stage_ft", "alarm_input_available", "alarm_reference_stage_ft"]
    pd.testing.assert_frame_equal(original.loc[at_issue_and_horizon, columns], updated.loc[at_issue_and_horizon, columns])


def test_receipt_cutoff_controls_rapid_rise_reference():
    index = pd.date_range("2000-01-01", periods=11, freq=data.STEP, tz="UTC")
    reading = pd.DataFrame({"observation_time": [index[0]], "available_time": [index[9]], "stage_ft": [3.0]})
    arrivals = upstream_ridge._grid_arrivals(reading, None, data.FLOOR_FT)

    assert pd.isna(upstream_ridge._known_lag(arrivals, index, 8).iloc[8])
    assert upstream_ridge._known_lag(arrivals, index, 9).iloc[9] == 3.0


def test_training_label_revision_received_in_holdout_does_not_change_the_fit(historical_fixture):
    local, upstream, spec = historical_fixture
    original = upstream_ridge.run_comparison(local, {"08167000": upstream}, spec).forecasts
    revision = local.iloc[[63]].assign(available_time=spec.test_start.iloc[0], stage_ft=99.0)
    changed = upstream_ridge.run_comparison(pd.concat([local, revision]), {"08167000": upstream}, spec).forecasts

    columns = ["ridge_alpha", "ridge_local_stage_ft", "ridge_upstream_stage_ft"]
    pd.testing.assert_frame_equal(original[columns], changed[columns])


def test_direct_warning_calibration_and_scores_ignore_held_out_outcomes(historical_fixture):
    local, upstream, spec = historical_fixture
    original = upstream_ridge.run_comparison(local, {"08167000": upstream}, spec, direct_warning=True)
    changed_local = local.copy()
    changed_local.loc[694, "stage_ft"] += 20.0
    changed = upstream_ridge.run_comparison(changed_local, {"08167000": upstream}, spec, direct_warning=True)

    pd.testing.assert_frame_equal(original.head_calibration, changed.head_calibration)
    calibration = original.head_calibration
    assert calibration.false_alarm_episodes.le(calibration.false_alarm_cap).all()
    assert len(original.head_event_leads) == 2
    at_issue = original.forecasts.issue_time.eq(local.observation_time.iloc[690]) & original.forecasts.horizon.eq("1h")
    columns = ["logit_local_score", "logit_upstream_score", "logit_local_alarm", "logit_upstream_alarm"]
    assert original.forecasts.loc[at_issue, columns[:2]].notna().all().all()
    pd.testing.assert_frame_equal(original.forecasts.loc[at_issue, columns], changed.forecasts.loc[at_issue, columns])


def test_onset_warning_issues_before_outcomes_arrive_and_compares_against_fixed_ridge(historical_fixture):
    local, upstream, spec = historical_fixture
    original = upstream_ridge.run_comparison(
        local, {"08167000": upstream}, spec, onset_warning=True, lower_ridge_thresholds=True,
    )
    target = local.observation_time.iloc[694]
    changed = upstream_ridge.run_comparison(
        local[local.observation_time.ne(target)], {"08167000": upstream}, spec,
        onset_warning=True, lower_ridge_thresholds=True,
    )

    pd.testing.assert_frame_equal(original.head_calibration, changed.head_calibration)
    pd.testing.assert_frame_equal(original.ridge_threshold_calibration, changed.ridge_threshold_calibration)
    at_issue = original.forecasts.target_time.eq(target) & original.forecasts.horizon.eq("1h")
    columns = ["logit_onset_local_score", "logit_onset_upstream_score", "logit_onset_local_alarm"]
    assert changed.forecasts.loc[at_issue, "observed_target_stage_ft"].isna().all()
    assert original.forecasts.loc[at_issue, columns[:2]].notna().all().all()
    pd.testing.assert_frame_equal(original.forecasts.loc[at_issue, columns], changed.forecasts.loc[at_issue, columns])
    assert set(original.head_warning_summary.model) == {"ridge_local", "logit_onset_local", "logit_onset_upstream"}
    assert "logit_onset_upstream_target_aligned_gained_30_minutes" in original.head_event_leads
    assert "ridge_local_calibrated_target_aligned_gained_30_minutes" in original.calibrated_event_leads
    warnings = original.forecasts[original.forecasts.horizon.eq("1h")]
    pd.testing.assert_series_equal(
        warnings.ridge_local_calibrated_stage_ft, warnings.ridge_local_stage_ft, check_names=False,
    )


def test_onset_labels_cover_only_the_hour_before_crossing_and_exclude_unknown_outcomes():
    index = pd.date_range("2000-01-01", periods=64, freq=data.STEP, tz="UTC")
    stage = pd.Series(2.0, index=index)
    stage.iloc[32:44] = 8.0
    stage.iloc[29] = np.nan

    labels, observed = upstream_ridge._onset_labels(stage)
    assert np.flatnonzero(labels).tolist() == [28, 29, 30, 31]
    assert np.flatnonzero(labels & observed).tolist() == [30, 31]
    assert not observed[-1]


def test_warning_threshold_respects_false_alarm_budget():
    index = pd.date_range("2000-01-01", periods=192, freq=data.STEP, tz="UTC")
    stage = pd.Series(2.0, index=index)
    stage.iloc[100:112] = 8.0
    val = np.arange(len(index)) >= 16
    scores = np.zeros(val.sum())
    scores[40 - 16] = 0.6  # Unmatched, fully observed episode.
    scores[97 - 16] = 0.8  # An early hit, 45 minutes before the first crossing.

    choice = upstream_ridge._select_warning_threshold(
        scores, stage, events.rapid_rise_events(stage, 4.0), np.ones(val.sum(), dtype=bool), val, cap=0,
    )
    assert choice["threshold"] == 0.8
    assert choice["false_alarm_episodes"] == 0
    assert choice["hits_with_lead_ge_30min"] == 1


def test_onset_calibration_requires_a_real_crossing_within_the_flagged_hour():
    index = pd.date_range("2000-01-01", periods=192, freq=data.STEP, tz="UTC")
    stage = pd.Series(2.0, index=index)
    stage.iloc[100:112] = 8.0
    val = np.arange(len(index)) >= 16
    scores = np.zeros(val.sum())
    scores[[40 - 16, 92 - 16, 97 - 16]] = [0.6, 0.95, 0.8]

    choice = upstream_ridge._select_warning_threshold(
        scores, stage, events.rapid_rise_events(stage, 4.0), np.ones(val.sum(), dtype=bool), val, cap=0, onset=True,
    )
    assert choice["threshold"] == 0.8
    assert choice["valid_onset_hits_ge_30min"] == 1
    assert choice["false_alarm_episodes"] == 0


def test_ridge_threshold_keeps_target_aligned_warning_and_rejects_false_alarm():
    index = pd.date_range("2000-01-01", periods=160, freq=data.STEP, tz="UTC")
    stage = pd.Series(2.0, index=index)
    stage.iloc[100:112] = 8.0
    val = np.arange(len(index)) >= 16
    local = np.zeros(val.sum())
    challenger = local.copy()
    challenger[40 - 16] = 4.4
    challenger[97 - 16] = 5.2
    thresholds, rows = upstream_ridge._calibrate_ridge_thresholds(
        {"ridge_local": local, "ridge_rain": challenger}, stage, np.ones(val.sum(), dtype=bool), val,
    )

    assert thresholds == {"ridge_local": 4.0, "ridge_rain": 5.0}
    chosen = next(row for row in rows if row["model"] == "ridge_rain" and row["selected"])
    assert chosen["false_alarm_cap"] == chosen["false_alarm_episodes"] == 0
    assert chosen["valid_target_hits_ge_30min"] == 1


def test_lower_ridge_threshold_keeps_the_observed_event_definition_and_false_alarm_cap():
    index = pd.date_range("2000-01-01", periods=160, freq=data.STEP, tz="UTC")
    stage = pd.Series(2.0, index=index)
    stage.iloc[100:112] = 8.0
    val = np.arange(len(index)) >= 16
    local = np.zeros(val.sum())
    challenger = local.copy()
    challenger[[40 - 16, 97 - 16]] = [2.8, 3.2]

    thresholds, rows = upstream_ridge._calibrate_ridge_thresholds(
        {"ridge_local": local, "ridge_rain": challenger}, stage, np.ones(val.sum(), dtype=bool), val,
        lower_thresholds=True,
    )
    assert thresholds == {"ridge_local": 4.0, "ridge_rain": 3.0}
    chosen = next(row for row in rows if row["model"] == "ridge_rain" and row["selected"])
    assert chosen["valid_target_hits_ge_30min"] == 1
    assert chosen["false_alarm_cap"] == chosen["false_alarm_episodes"] == 0


def test_ridge_alarm_calibration_is_independent_of_held_out_stage(historical_fixture):
    local, upstream, spec = historical_fixture
    original = upstream_ridge.run_comparison(local, {"08167000": upstream}, spec, calibrate_ridge_warning=True)
    changed_local = local.copy()
    changed_local.loc[700, "stage_ft"] += 20
    changed = upstream_ridge.run_comparison(changed_local, {"08167000": upstream}, spec, calibrate_ridge_warning=True)

    pd.testing.assert_frame_equal(original.ridge_threshold_calibration, changed.ridge_threshold_calibration)
    assert original.calibrated_warning_summary.threshold_ft.iloc[0] == 4.0


def test_two_cycles_count_as_30_extra_minutes():
    index = pd.date_range("2000-01-01", periods=64, freq=data.STEP, tz="UTC")
    stage = pd.Series(2.0, index=index)
    stage.iloc[28:] = 8.0
    test = np.arange(len(index)) >= 16
    predictions = pd.DataFrame({"alarm_reference_stage_ft": 2.0, "alarm_input_available": True,
                                "ridge_local_stage_ft": 2.0, "ridge_upstream_stage_ft": 2.0}, index=index[test])
    predictions.loc[index[27], "ridge_local_stage_ft"] = 8.0
    predictions.loc[index[25], "ridge_upstream_stage_ft"] = 8.0
    event_leads, summary = upstream_ridge._warning_comparison(
        predictions, stage, events.rapid_rise_events(stage, 4.0), test, 1,
    )

    row = event_leads.iloc[0]
    assert row.ridge_local_alarm_time == index[27]
    assert row.ridge_upstream_alarm_time == index[25]
    assert row.extra_lead_minutes == 30
    assert row.gained_30_minutes
    assert summary[0]["hits_with_lead_ge_30min"] == 0
    assert summary[1]["hits_with_lead_ge_30min"] == 1


def test_quiet_replay_and_missing_outcome_alarm(historical_fixture):
    local, upstream, spec = historical_fixture
    quiet = upstream_ridge.run_comparison(local.assign(stage_ft=2.0), {"08167000": upstream}, spec)
    assert quiet.event_leads.empty
    assert quiet.warning_summary.false_alarm_episodes.eq(0).all()

    index = local.observation_time.iloc[:64]
    stage = pd.Series(2.0, index=pd.DatetimeIndex(index))
    stage.iloc[28] = np.nan
    test = np.arange(len(index)) >= 16
    predictions = pd.DataFrame({"alarm_reference_stage_ft": 2.0, "alarm_input_available": True,
                                "ridge_local_stage_ft": 2.0, "ridge_upstream_stage_ft": 2.0}, index=stage.index[test])
    predictions.loc[stage.index[24], "ridge_upstream_stage_ft"] = 8.0
    _, summary = upstream_ridge._warning_comparison(predictions, stage, events.rapid_rise_events(stage, 4.0), test, 1)
    assert summary[1]["unscorable_unmatched_episodes"] == 1
    assert summary[1]["false_alarm_episodes"] == 0
