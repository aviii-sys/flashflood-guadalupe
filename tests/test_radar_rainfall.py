import numpy as np
import pandas as pd
import pytest

from flashflood.radar_rainfall import RAIN_COLUMNS, rain_features, rain_features_for_folds
from scripts.audit_mrms_early_signal import compare_bursts
from scripts.audit_radar_coverage import coverage_table


def test_radar_uses_archive_receipt_time_and_reports_staleness():
    observations = pd.DataFrame({
        "observation_time": ["2025-07-05T02:00Z", "2025-07-05T03:00Z"],
        "available_time": ["2025-07-05T02:03Z", "2025-07-05T03:17Z"],
        RAIN_COLUMNS[0]: [1.0, 8.0], RAIN_COLUMNS[1]: [2.0, 9.0],
    })
    clock = pd.date_range("2025-07-05T02:00Z", "2025-07-05T04:30Z", freq="15min")
    features = rain_features(observations, clock)

    assert features.loc["2025-07-05T02:00Z", "rain_input_quality"] == "unavailable"
    assert features.loc["2025-07-05T03:00Z", RAIN_COLUMNS[1]] == 2.0
    assert features.loc["2025-07-05T03:15Z", RAIN_COLUMNS[1]] == 2.0
    assert features.loc["2025-07-05T03:30Z", RAIN_COLUMNS[1]] == 9.0
    assert features.loc["2025-07-05T04:30Z", "rain_input_quality"] == "stale"
    assert np.isnan(features.loc["2025-07-05T04:30Z", RAIN_COLUMNS[1]])


def test_quarter_hour_radar_uses_receipt_times_and_a_shorter_staleness_limit():
    observations = pd.DataFrame({
        "observation_time": ["2024-07-24T13:00Z", "2024-07-24T13:15Z"],
        "available_time": ["2024-07-24T13:04Z", "2024-07-24T13:19Z"],
        "accumulation_minutes": 15,
        RAIN_COLUMNS[0]: [0.0, 8.0], RAIN_COLUMNS[1]: [0.0, 9.0],
    })
    clock = pd.date_range("2024-07-24T13:15Z", "2024-07-24T14:00Z", freq="15min")
    features = rain_features(observations, clock)

    assert features[RAIN_COLUMNS[1]].iloc[:3].tolist() == [0.0, 9.0, 9.0]
    assert features.rain_input_quality.iloc[-1] == "stale"
    assert np.isnan(features[RAIN_COLUMNS[1]].iloc[-1])
    with pytest.raises(ValueError, match="single accumulation duration"):
        rain_features(observations.assign(accumulation_minutes=[15, 60]), clock)


def test_rainfall_history_uses_exact_hours_and_respects_late_data_and_revisions():
    hourly = pd.date_range("2024-11-05T00:00Z", periods=6, freq="h")
    observations = pd.DataFrame({
        "observation_time": hourly,
        "available_time": hourly + pd.Timedelta(minutes=5),
        RAIN_COLUMNS[0]: [1., 2., 3., 4., 5., 6.],
        RAIN_COLUMNS[1]: 0.0,
        "comfort_to_spring_branch_coverage": 1.0,
    })
    observations.loc[3, "available_time"] = pd.Timestamp("2024-11-05T05:30Z")
    revision = observations.iloc[[4]].assign(
        available_time=pd.Timestamp("2024-11-05T05:45Z"),
        above_comfort_mm=50.0, comfort_to_spring_branch_coverage=0.8,
    )
    clock = pd.date_range("2024-11-05T05:15Z", "2024-11-05T06:30Z", freq="15min")
    base = rain_features(observations, clock, include_history=True)
    updated = rain_features(pd.concat([observations, revision]), clock, include_history=True)

    assert updated[RAIN_COLUMNS[0]].iloc[:3].tolist() == [6.0, 6.0, 6.0]
    assert pd.isna(updated.above_comfort_3h_mm.iloc[0])
    assert updated.above_comfort_3h_mm.iloc[1:3].tolist() == [15.0, 60.0]
    assert updated.above_comfort_6h_mm.iloc[1:3].tolist() == [21.0, 66.0]
    assert updated.comfort_to_spring_branch_6h_mm.iloc[1] == 0.0
    assert pd.isna(updated.comfort_to_spring_branch_6h_mm.iloc[2])
    assert pd.isna(updated.above_comfort_6h_mm.iloc[-1])
    pd.testing.assert_frame_equal(base.iloc[:2], updated.iloc[:2])


def test_rainfall_history_reconstructs_backfilled_hours_in_training_only():
    hourly = pd.date_range("2021-10-14T00:00Z", periods=6, freq="h")
    observations = pd.DataFrame({
        "observation_time": hourly, "available_time": "2023-03-01T00:00Z",
        RAIN_COLUMNS[0]: 2.0, RAIN_COLUMNS[1]: 1.0,
    })
    clock = pd.date_range("2021-10-14T05:15Z", periods=2, freq="15min")
    features = rain_features_for_folds(observations, clock, np.array([True, False]), 15, include_history=True)

    assert features.above_comfort_6h_mm.iloc[0] == 12.0
    assert features.rain_availability_source.iloc[0] == "training_delay_assumed"
    assert pd.isna(features.above_comfort_6h_mm.iloc[1])


def test_early_signal_screen_excludes_late_bursts_and_matches_rainy_control():
    clock = pd.date_range("2024-07-24T13:00Z", periods=3, freq="15min")
    quarter_column = "quarter_above_comfort_mm"
    storm = pd.DataFrame({
        "minutes_from_cutoff": [-15, 0, 15],
        quarter_column: [0.5, 2.0, 10.0],
        "hourly_above_comfort_mm": 1.0,
        "quarter_rain_observation_time": clock - pd.Timedelta(minutes=15),
        "quarter_rain_available_time": clock - pd.Timedelta(minutes=10),
        "observed_rise_ft": 0.0,
    }, index=clock)
    control = storm.assign(**{quarter_column: [0.0, 3.0, 0.0]})

    result = compare_bursts(storm, control, "above_comfort")
    assert result["storm_peak_quarter_mm_by_cutoff"] == 2.0
    assert result["adequate_coverage"]
    assert not result["distinct_early_burst"]
    assert compare_bursts(storm, control.assign(**{quarter_column: 1.0}), "above_comfort")["distinct_early_burst"]


def test_missing_frames_and_low_coverage_do_not_turn_into_zero_rainfall():
    observations = pd.DataFrame({
        "observation_time": ["2025-07-05T02:00Z", "2025-07-05T03:00Z"],
        "available_time": ["2025-07-05T02:03Z", None],
        RAIN_COLUMNS[0]: [1.0, np.nan], RAIN_COLUMNS[1]: [10.0, np.nan],
        "comfort_to_spring_branch_coverage": [0.8, np.nan],
    })
    clock = pd.date_range("2025-07-05T02:15Z", periods=1, freq="15min")
    features = rain_features(observations, clock)
    assert features.rain_input_quality.iloc[0] == "partial"
    assert np.isnan(features[RAIN_COLUMNS[1]].iloc[0])


def test_observed_rainfall_needs_a_valid_receipt_time():
    observations = pd.DataFrame({"observation_time": ["2025-07-05T02:00Z"], "available_time": [None],
                                 RAIN_COLUMNS[0]: [1.0], RAIN_COLUMNS[1]: [0.0]})
    clock = pd.date_range("2025-07-05T02:15Z", periods=1, freq="15min")
    with pytest.raises(ValueError, match="requires both"):
        rain_features(observations, clock)


def test_simulated_backfill_receipt_is_used_only_in_training():
    observations = pd.DataFrame({
        "observation_time": ["2021-10-14T02:00Z", "2021-10-14T03:00Z"],
        "available_time": ["2023-03-01T00:00Z", "2023-03-01T00:00Z"],
        RAIN_COLUMNS[0]: [1.0, 8.0], RAIN_COLUMNS[1]: [2.0, 9.0],
    })
    clock = pd.date_range("2021-10-14T02:00Z", "2021-10-14T03:30Z", freq="15min")
    features = rain_features_for_folds(observations, clock, clock.hour == 2, backfill_delay_minutes=15)

    assert features.loc["2021-10-14T02:00Z", "rain_input_quality"] == "unavailable"
    assert features.loc["2021-10-14T02:15Z", "rain_availability_source"] == "training_delay_assumed"
    assert features.loc["2021-10-14T03:15Z", "rain_input_quality"] == "unavailable"


def test_coverage_audit_distinguishes_simulated_training_from_archive_test():
    clock = pd.date_range("2021-01-01", "2021-01-03", freq="15min", tz="UTC")
    local = pd.DataFrame({"observation_time": clock, "available_time": clock, "stage_ft": 2.0})
    frames = clock[::4]
    radar = pd.DataFrame({"observation_time": frames, "available_time": pd.Timestamp("2021-04-01", tz="UTC"),
                          RAIN_COLUMNS[0]: 2.0, RAIN_COLUMNS[1]: 1.0})
    windows = pd.DataFrame({
        "window": ["train", "holdout"], "partition": ["training", "test"],
        "start": ["2021-01-01T06:00Z", "2021-01-02T06:00Z"],
        "end": ["2021-01-01T08:00Z", "2021-01-02T08:00Z"],
    })
    coverage = coverage_table(local, radar, windows, stage_delay=15, backfill_delay=15).set_index("window")

    assert coverage.loc["train", "training_delay_assumed_issue_times"] == 9
    assert coverage.loc["train", "wet_without_rapid_rise_issue_times"] == 9
    assert coverage.loc["holdout", "training_delay_assumed_issue_times"] == 0
    assert coverage.loc["holdout", "radar_coverage_fraction"] == 0.0
