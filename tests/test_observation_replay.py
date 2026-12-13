from pathlib import Path

import pandas as pd
import pytest

from flashflood.observation_replay import load_observations, replay_persistence


@pytest.fixture
def observations():
    return load_observations(Path(__file__).parent / "fixtures" / "synthetic_observation_replay.csv")


def test_late_reading_cannot_change_earlier_forecasts(observations):
    start, end = "2000-01-01T00:15Z", "2000-01-01T00:45Z"
    original = replay_persistence(observations, start, end)
    observations.loc[1, "stage_ft"] = 99.0  # Observed at 00:15, received at 00:45.
    changed = replay_persistence(observations.iloc[::-1], start, end)

    before_receipt = original["issue_time"] < pd.Timestamp(end)
    pd.testing.assert_frame_equal(original[before_receipt], changed[before_receipt])
    assert changed.loc[before_receipt, "predicted_stage_ft"].eq(3.1).all()
    assert changed.loc[~before_receipt, "predicted_stage_ft"].eq(99.0).all()


def test_missing_future_observations_do_not_suppress_issuance(observations):
    issue_time = "2000-01-01T00:00Z"
    with_future = replay_persistence(observations, issue_time, issue_time)
    without_future = replay_persistence(observations.iloc[:1], issue_time, issue_time)

    pd.testing.assert_frame_equal(with_future, without_future)
    assert len(without_future) == 4
    assert without_future["predicted_stage_ft"].eq(3.1).all()


def test_all_four_target_times_are_relative_to_issue_time(observations):
    issue_time = "2000-01-01T00:45Z"  # The input was observed 30 minutes before issuance.
    forecasts = replay_persistence(observations, issue_time, issue_time)

    assert forecasts["target_time"].tolist() == list(pd.to_datetime([
        "2000-01-01T01:00Z", "2000-01-01T01:15Z", "2000-01-01T01:45Z", "2000-01-01T03:45Z",
    ]))
    assert forecasts["station"].eq("08167500").all()
    assert forecasts["model"].eq("persistence").all()
    assert forecasts["input_observation_time"].eq(pd.Timestamp("2000-01-01T00:15Z")).all()


def test_stale_input_is_flagged_using_observation_age(observations):
    issue_time = "2000-01-01T00:45Z"
    at_limit = replay_persistence(observations, issue_time, issue_time)
    stale = replay_persistence(observations, issue_time, issue_time, stale_after_minutes=29)

    assert at_limit["input_quality"].eq("ok").all()
    assert stale["input_quality"].eq("stale").all()
    assert stale["input_available_time"].eq(pd.Timestamp(issue_time)).all()
    assert stale["predicted_stage_ft"].isna().all()


def test_unavailable_input_is_reported_for_each_horizon(observations):
    issue_time = "1999-12-31T23:45Z"
    forecasts = replay_persistence(observations, issue_time, issue_time)

    assert len(forecasts) == 4
    assert forecasts["input_quality"].eq("unavailable").all()
    assert forecasts[["predicted_stage_ft", "input_observation_time", "input_available_time"]].isna().all().all()


def test_archived_usgs_stage_requires_explicit_delay(tmp_path):
    path = tmp_path / "iv_08167500_2000-01-01_2000-01-01.csv"
    path.write_text("datetime,site_no,00065,00065_cd\n2000-01-01 00:00:00+00:00,08167500,3.1,A\n")
    observations = load_observations(tmp_path)
    start, end = "2000-01-01T00:00Z", "2000-01-01T00:15Z"

    with pytest.raises(ValueError, match="explicit simulated delay"):
        replay_persistence(observations, start, end)
    forecasts = replay_persistence(observations, start, end, simulated_delay_minutes=15)
    before_receipt = forecasts["issue_time"] == pd.Timestamp(start)
    assert forecasts.loc[before_receipt, "input_quality"].eq("unavailable").all()
    issued = forecasts[~before_receipt]
    assert issued["predicted_stage_ft"].eq(3.1).all()
    assert issued["availability_source"].eq("simulated").all()
    assert issued["simulated_delay_minutes"].eq(15).all()
    assert issued["input_available_time"].eq(pd.Timestamp(end)).all()


def test_out_of_order_arrival_cannot_replace_a_newer_sample(observations):
    # The 01:00 sample arrived at 01:20, then the much older 00:15 sample arrived at 01:25.
    observations.loc[1, "available_time"] = "2000-01-01T01:25Z"
    forecasts = replay_persistence(observations, "2000-01-01T01:30Z", "2000-01-01T01:30Z")

    assert forecasts["input_quality"].eq("ok").all()
    assert forecasts["predicted_stage_ft"].eq(4.4).all()
