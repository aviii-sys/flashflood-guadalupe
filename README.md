# Flash-flood forecasting at USGS 08167500 (Guadalupe River near Spring Branch, TX)

Research project: can a Transformer-LSTM hybrid improve multi-horizon (15 min, 30 min, 1 h, 3 h) river-stage forecasting and rapid-rise anticipation beyond well-evaluated GRU, LSTM and classical baselines, under sparse extreme-event data? **The stage-only hybrid has been trained and evaluated and did not beat the baselines** (`reports/HYBRID_H1_REPORT.md`); the rest of the work is data audit, baselines, deep baselines and a strict evaluation framework. Current findings are in `reports/` (latest: `PHASE1E_REPORT.md`, GRU 24 h versus 72 h input window: 72 h not adopted; `PHASE1E_ONSET_TIMING.md`, how late the forecasts are; a historical-replay viewer of the saved forecasts is in `dashboard/replay/` (not live); the hybrid Transformer-LSTM (`docs/HYBRID_H1_PROTOCOL.md`) was trained on the six folds with 3 seeds and met neither pre-registered criterion, so by the stop rule there is no further stage-only tuning (warning-lead evaluation of the baselines is in `reports/hybrid_h0/`); a separate tabular side experiment on owner-supplied data is in `reports/TABULAR_FLOOD_REPORT.md`; the first-evaluation progress dashboard is `dashboard/evaluation/index.html` with the presentation pack `docs/FACULTY_EVALUATION_PREP.md`; cross-validation: `PHASE1D_REPORT.md`; upstream inputs: `docs/UPSTREAM_INPUT_FEASIBILITY.md`; guide brief: `docs/GUIDE_BRIEF.md`).

**Integrity rules in force:** the 2022+ test period and in fact the whole 2007-2026 record have been inspected, so every result is *exploratory*; nothing is tuned on held-out data; official NWS flood stages (25/30/36/39 ft) are kept separate from experimental targets (stage >= 10/15 ft; rises of 4/8 ft in 3 h); all protocols were written before the experiments they govern and every deviation is logged in them (see `docs/`, `experiments/REGISTRY.md`).

## Setup
```
brew install uv libomp                  # macOS (libomp is needed by XGBoost)
uv venv --python 3.11 && uv pip install -e .      # or: uv pip install -r requirements.lock
.venv/bin/python -m pytest -q
```
Two machine-specific warnings: (1) **PyTorch and XGBoost crash (segmentation fault, OpenMP clash) when used in the same process**: run deep and classical stages as separate processes (the Phase 1D runner has `--stage dl` and `--stage classical`). (2) Long trainings pause if the Mac sleeps; use `caffeinate -i -w <pid>`.

## Layout
| Path | Contents |
|---|---|
| `src/flashflood/` | library: `data` (loading, causal features), `events` (events, alarms, matching), `splits`, `folds` (blocked CV), `metrics`, `models` (classical), `experiment` (shared context), `seq` and `dl` (deep models) |
| `scripts/` | one script per step: `fetch_*` (data), `audit_*` and `build_*` (datasets), `run_phase1a/b/c/d/e` (experiments), `eval_phase1c/d/e` and `make_*tables` (evaluation), `assess_upstream_inputs.py` and related (feasibility study) |
| `docs/` | protocols fixed before each experiment (`PHASE1A..1E`), feasibility study, guide brief; `docs/archive/` keeps superseded drafts |
| `experiments/REGISTRY.md` | every experiment: where it lives, its protocol, its status (primary, archived, exploratory) |
| `reports/` | reports per phase and all tables, figures, run artifacts (checkpoints with SHA-256 manifests); `*_original_strict` and `FIRST_RUN_INVALID_*` are preserved on purpose |
| `data/raw`, `data/processed` | fetched data (re-creatable with the fetch scripts; checksums in `data/raw/MANIFEST.sha256`) |
| `dashboard/replay/` | historical-replay dashboard of the saved out-of-fold forecasts: `index.html` (open in a browser, works offline), template, README, screenshots; built by `scripts/build_replay_dashboard.py` |
| `dashboard/evaluation/` | faculty evaluation dashboard (first-evaluation progress review) built from the saved result tables: `index.html`, template, README, screenshots, optional browser check; built by `scripts/build_evaluation_dashboard.py` |
| `tests/` | leakage, protocol, metric, onset-timing and dashboard tests (`test_phase1a..1e.py`, `test_onset.py`, `test_replay.py`, `test_evaluation_dashboard.py`, `test_upstream_protocol_support.py`) |

## Milestone 1 observation replay

The replay issues USGS 08167500 persistence forecasts from local stage on an inclusive 15-minute UTC grid. Each issue time yields a CSV row for 15 min, 30 min, 1 h and 3 h. The input is the newest valid observation received by the issue time. Target observations are only needed for subsequent scoring. The saved experiment viewer is documented in [dashboard/replay](dashboard/replay/README.md).

Run a seven-cycle smoke replay with a **synthetic test fixture** from the repository root after setup.

```sh
.venv/bin/python scripts/run_observation_replay.py --observations tests/fixtures/synthetic_observation_replay.csv --start 1999-12-31T23:45Z --end 2000-01-01T01:15Z > /tmp/flashflood-m1-synthetic.csv
```

The CSV gives the station, model, issue and target times, predicted stage in feet, and the observation and availability times of the input. `ok` means a usable reading at most 30 minutes old, `stale` means an older reading, and `unavailable` means no usable reading has arrived. The latter two statuses have a blank prediction. `--stale-after-minutes` sets the age limit. Non-finite stage and values at or below the project's sensor floor are excluded. A replay CSV uses `observation_time`, `stage_ft`, and `available_time` for any recorded receipt timestamps. `station` is optional and, if included, must be `08167500`.

For a historical run, pass the project's `data/raw/usgs_iv/` directory containing `iv_08167500_*.csv` or pass one of those files. You can also fetch a small window of stage observations from the [USGS continuous-data API](https://api.waterdata.usgs.gov/docs/ogcapi/migration/#migrating-from-iv-to-continuous) into a separate file.

```sh
.venv/bin/python - <<'PY'
from dataretrieval import waterdata

stage, _ = waterdata.get_continuous(
    monitoring_location_id="USGS-08167500",
    parameter_code="00065",
    time="2025-07-04T23:00:00Z/2025-07-05T06:00:00Z",
)
stage[["time", "value"]].rename(columns={"time": "observation_time", "value": "stage_ft"}).assign(
    station="08167500"
).to_csv("/tmp/flashflood-m1-usgs.csv", index=False)
PY
.venv/bin/python scripts/run_observation_replay.py --observations /tmp/flashflood-m1-usgs.csv --start 2025-07-05T00:00Z --end 2025-07-05T03:00Z --simulated-delay-minutes 15 > /tmp/flashflood-m1-historical.csv
```

Archived readings without receipt timestamps require an explicit delay, including when assuming zero minutes. Availability is simulated as observation time plus that delay and the CSV labels it `simulated` with the delay in minutes. The 15-minute example is a replay assumption. It does not measure USGS latency or recover the version of each reading originally published.

## Ridge comparison with upstream stage

The comparison fits a local-stage ridge and a local-plus-upstream ridge on the same chronological folds. It reuses the Ridge H fitter with receipt-aware features covering up to 24 hours. For each fold and horizon, the local model selects the regularization strength on the validation block and both models use that value. Local stage and the reference for the rapid-rise rule must have arrived by the issue time. Upstream inputs include relative stage, earlier rises, and missing-data indicators. Forecasts are issued on the same rows in both models, even during upstream gaps or when a target observation is missing.

Place the Spring Branch (`08167500`) files in `data/raw/usgs_iv` and full-record stage CSVs from the seven gauges in the [upstream protocol](docs/UPSTREAM_INPUT_PROTOCOL.md#32-upstream-gauge-selection-and-reliability) in a separate directory. The files can use the USGS archive format or the replay CSV format described above, with names beginning `iv_<station>_` or `<station>_`. Fetch continuous USGS stage (`00065`) using the example above, substituting the upstream station codes and requesting one year at a time. The cached upstream event windows alone give sparse training coverage. The default fold specification is the six Phase 1D blocks. Use `--fold-spec` for a smaller chronological run and `--upstream-station` (repeatable) for a subset of gauges.

```sh
.venv/bin/python scripts/run_upstream_ridge.py \
  --local data/raw/usgs_iv --upstream-directory data/raw/upstream/full_iv \
  --simulated-delay-minutes 15 --out /tmp/flashflood-upstream-ridge
```

The output directory must be new. It contains paired stage forecasts and per-fold RMSE for 15 min, 30 min, 1 h and 3 h. The 1 h warning evaluation uses the experimental 4 ft in 3 h rise rule and the repository's alarm hysteresis and matching tolerance. `event_leads.csv` gives both models' first matched alarm times and the additional lead for events matched by both models. `gained_30_minutes` requires the upstream alarm to be early and at least 30 minutes ahead of the local alarm. Newly detected events are tracked separately. `warning_summary.csv` records confirmed false alarms, unmatched alarms with insufficient observed outcomes, and scorable coverage. These are retrospective tests under the specified receipt-delay assumption.

### Direct rapid-rise warning pilot

The optional `--direct-warning` comparison trains class-weighted logistic regression on whether the 4 ft in 3 h criterion will be met at the 1 h target time. One model sees local stage and the other sees the same local features plus upstream stage. Keep the ridge stage forecasts and their alarm rule as the reference. For both direct models, the validation cap is the number of confirmed false alarms from the local ridge in the same period. Select from thresholds 0.05 to 0.95 in steps of 0.05, plus an option that emits zero alarms. Maximize events detected at least 30 minutes early, then all early detections, then favor fewer false alarms and a stricter threshold. Scores from the class-weighted fit are used to rank and flag risk.

The exploratory pilot uses complete April to November windows with 2015 for fitting, 2016 for calibration and 2018 for held-out assessment. The raw values and the observed rapid-rise criterion are retained. The three seasons omit intervening periods and provide a bounded comparison. The holdout has been inspected in earlier repository work.

```sh
.venv/bin/python scripts/fetch_ridge_stage.py \
  --window 2015-04-01/2015-11-30 --window 2016-04-01/2016-11-30 \
  --window 2018-04-01/2018-11-30 --out data/raw/upstream_warning_pilot
.venv/bin/python scripts/run_upstream_ridge.py \
  --local data/raw/upstream_warning_pilot --upstream-directory data/raw/upstream_warning_pilot \
  --fold-spec experiments/upstream_warning_pilot_folds.csv --simulated-delay-minutes 15 \
  --direct-warning --out /tmp/flashflood-upstream-warning-pilot
```

Use `direct_warning_calibration.csv` to verify the selected thresholds and validation false-alarm cap. Use `direct_warning_event_leads.csv` and `direct_warning_summary.csv` for the held-out results. Compare both the gain on detected events and the number of newly detected events against confirmed false alarms and scorable exposure.

The follow-up adds the 2016 and 2018 seasons to the training data after the first pilot, where the 2015 training season had limited examples of upstream-led floods. It uses the 2019 and 2021 seasons for validation and scores the 2025 and 2026 seasons separately with the same fit and calibration periods. The thresholds, evaluation rule, forecast horizons and 15-minute receipt-delay assumption are the same as in the pilot. Download the four additional April to November windows with `fetch_ridge_stage.py` into the pilot data directory. Run the comparison with `--fold-spec experiments/upstream_warning_followup_folds.csv` and a new output directory. The intervening windows without archives stay missing. Results remain exploratory, and recent USGS values may be provisional.

## Radar rainfall pilot

`fetch_mrms_qpe.py` samples NOAA's `RadarOnly_QPE_01H` product from the [public MRMS archive](https://registry.opendata.aws/noaa-mrms-pds/). It crops each GRIB2 frame using GDAL (`gdalinfo` and `gdal_translate`) and averages grid cells above Comfort and between Comfort and Spring Branch using USGS basin polygons. Each zone must have at least 85% valid area. The CSV stores each frame's end time, S3 `Last-Modified` timestamp, coverage and basin means in mm. The S3 timestamp is an archive availability proxy. Forecasts use only frames archived by issue time and flag values older than 75 minutes. Each frame is a rolling one-hour estimate.

With the 2021 and 2025 stage archives from the preceding experiments available, run the following commands from the repository root. The case check uses a 10-minute sample of the radar-only product around July 5, 2025 and hourly samples for the July 7–8 rainy control. Its 1 mm basin-average threshold is a diagnostic for signal timing. The existing 4 ft in 3 h criterion defines the observed rapid-rise event.

```sh
radar=data/raw/mrms_radar
.venv/bin/python scripts/fetch_mrms_qpe.py \
  --window 2021-10-12T00:00Z/2021-10-15T23:00Z \
  --window 2025-06-11T00:00Z/2025-06-14T00:00Z \
  --window 2025-07-04T00:00Z/2025-07-09T23:00Z --out "$radar/hourly_pilot.csv"
.venv/bin/python scripts/fetch_mrms_qpe.py \
  --window 2025-07-04T22:00Z/2025-07-05T06:00Z \
  --cadence-minutes 10 --out "$radar/july5_timing.csv"
.venv/bin/python scripts/check_mrms_rainfall.py \
  --local data/raw/upstream_warning_pilot --storm-radar "$radar/july5_timing.csv" \
  --control-radar "$radar/hourly_pilot.csv" --out data/processed/radar_case_check
.venv/bin/python scripts/run_upstream_ridge.py \
  --local data/raw/upstream_warning_pilot --upstream-directory data/raw/upstream_warning_pilot \
  --fold-spec experiments/radar_rainfall_pilot_folds.csv --simulated-delay-minutes 15 \
  --radar-rainfall "$radar/hourly_pilot.csv" --radar-training-backfill-delay-minutes 15 \
  --out data/processed/radar_ridge_pilot_audited
```

The matched pilot fits on October 2021, selects one common ridge penalty on the June 2025 validation window, and evaluates the July 2025 window with **local stage**, **local stage plus radar**, and **local stage plus radar and upstream gauges**. The 2021 archive objects were re-uploaded well after their valid times. The 15-minute radar timing assumption applies only to backfilled frames used for training, where backfill means a gap of at least one day. Validation and test always use archive timestamps. The runner requires both radar zones to be usable for at least 80% of local-stage issue times in each partition and fits and scores the configurations on identical rows. Missing radar uses the model's missingness indicators. `radar_coverage.csv` records coverage and simulated training uses. `radar_case_summary.csv` and the timeline show whether the archive contained a rain signal by the 30-minute cutoff. Stage forecasts cover all four horizons and warning lead is evaluated at 1 h. The episode-start lead follows the existing matcher. The additional target-aligned audit reports the first alarm whose own target time falls on an observed crossing, so a sustained alarm cannot make the one-hour forecast look like it had a longer valid horizon. This is a small exploratory pilot over selected chronological windows.

### Radar warning calibration follow-up

`audit_radar_alarms.py` records the pilot's matched, false-alarm, and unscorable episodes using the same event and matching rules. It reports the predicted and observed rise, the rainfall frame available at issue time, and each upstream gauge's causal features at the start of an episode.

The follow-up fits on the sampled October 2021 and June 2025 windows, calibrates on July 4–9, 2025, and evaluates two separate June and July 2026 windows. July 2025 is development data for this comparison. The observed event remains a 4 ft rise in three hours. Keep the local-stage alert at a predicted 4 ft rise and allow the two radar models to choose among thresholds of 4, 4.5, 5, 6, 8, 10, 12, 16 or 20 ft, or no alert. Candidates must meet the local-stage false-alarm count on validation and have zero unmatched episodes with missing outcomes. Prefer the most target-aligned warnings with at least 30 minutes' lead, then more target-aligned early warnings, then fewer false alarms, then the stricter threshold. Report the held-out false-alarm counts even if the validation cap fails to hold. The two held-out windows were chosen around known events and their results are exploratory.

```sh
radar=data/raw/mrms_radar
.venv/bin/python scripts/audit_radar_alarms.py \
  --run data/processed/radar_ridge_pilot_audited --out data/processed/radar_false_alarm_audit
.venv/bin/python scripts/fetch_mrms_qpe.py \
  --window 2026-06-13T00:00Z/2026-06-18T23:00Z \
  --window 2026-07-13T00:00Z/2026-07-18T23:00Z --out "$radar/hourly_alarm_holdout.csv"
.venv/bin/python -c 'import pandas as pd; p="data/raw/mrms_radar/"; pd.concat([pd.read_csv(p+"hourly_pilot.csv"),pd.read_csv(p+"hourly_alarm_holdout.csv")]).to_csv(p+"hourly_alarm_followup.csv",index=False)'
.venv/bin/python scripts/run_upstream_ridge.py \
  --local data/raw/upstream_warning_pilot --upstream-directory data/raw/upstream_warning_pilot \
  --fold-spec experiments/radar_alarm_calibration_folds.csv --simulated-delay-minutes 15 \
  --training-window 2021-10-12T06:00Z/2021-10-15T23:45Z \
  --training-window 2025-06-11T06:00Z/2025-06-14T00:00Z \
  --radar-rainfall "$radar/hourly_alarm_followup.csv" --radar-training-backfill-delay-minutes 15 \
  --calibrate-ridge-warning --out data/processed/radar_alarm_calibration_followup
```

Use a fresh output directory when rerunning. `ridge_threshold_calibration.csv` lists all validation candidates and the selected thresholds. `calibrated_event_leads.csv` gives the target-aligned warning times on the held-out periods and `calibrated_warning_summary.csv` compares each model's confirmed false-alarm count with the local benchmark on the same exposure. The original 4 ft threshold results are also saved for comparison.

### Local-stage versus local-stage-plus-radar coverage study

The coverage table audits whole windows using the issue-time clock. It reports usable stage and both-zone radar coverage, training frames with simulated receipt times, scorable rapid-rise outcomes, and wet or dry issue times without a rapid rise at the one-hour target. For this data audit, a wet issue time has at least 1 mm in either zone and a dry one has at most 0.1 mm in both zones. These categories describe exposure. The forecast uses the same rainfall features and the observed warning criterion remains a 4 ft rise in 3 hours.

Fit on the August and October 2021 windows, validate on the May–June 2024 window, and score the July and November 2024 windows separately. The July 2025 and 2026 cases appear in the coverage table as prior-reviewed periods and do not feed the models or the new score. The selected evaluation windows span storms and intervening quiet or rainy periods. They are a retrospective sample informed by the repository's known event catalogue.

```sh
radar=data/raw/mrms_radar
stage=data/raw/upstream_warning_pilot
.venv/bin/python scripts/fetch_ridge_stage.py --station 08167500 \
  --window 2024-05-28/2024-06-06 --window 2024-07-19/2024-07-30 \
  --window 2024-10-31/2024-11-11 --out "$stage"
.venv/bin/python scripts/fetch_mrms_qpe.py --workers 8 \
  --window 2021-08-01T00:00Z/2021-08-05T23:00Z --window 2024-05-29T00:00Z/2024-06-05T23:00Z \
  --window 2024-07-20T00:00Z/2024-07-29T23:00Z --window 2024-11-01T00:00Z/2024-11-10T23:00Z \
  --out "$radar/hourly_local_radar_extension.csv"
.venv/bin/python -c 'import pandas as pd; p="data/raw/mrms_radar/"; d=pd.concat([pd.read_csv(p+"hourly_alarm_followup.csv"),pd.read_csv(p+"hourly_local_radar_extension.csv")]); d.drop_duplicates("observation_time").to_csv(p+"hourly_local_radar_coverage.csv",index=False)'
.venv/bin/python scripts/audit_radar_coverage.py \
  --local "$stage" --radar "$radar/hourly_local_radar_coverage.csv" \
  --windows experiments/radar_coverage_windows.csv --radar-training-backfill-delay-minutes 15 \
  --out data/processed/radar_local_coverage.csv
.venv/bin/python scripts/run_upstream_ridge.py --local "$stage" --local-and-radar-only \
  --fold-spec experiments/local_radar_coverage_folds.csv --simulated-delay-minutes 15 \
  --training-window 2021-08-01T06:00Z/2021-08-05T20:45Z \
  --training-window 2021-10-12T06:00Z/2021-10-15T20:45Z \
  --radar-rainfall "$radar/hourly_local_radar_coverage.csv" --radar-training-backfill-delay-minutes 15 \
  --calibrate-ridge-warning --out data/processed/local_radar_coverage_comparison
```

Use `event_leads.csv` and `warning_summary.csv` for the primary comparison at the fixed 4 ft alert threshold. The validation-only calibration is secondary. Evaluate target-aligned extra lead, misses, and false alarms over the same issue times. Keep newly detected events separate from lead gained on events detected by both models. Use fresh output paths for reruns, and reuse previously downloaded inputs when available.

### Can 15-minute radar support an earlier warning?

The timing audit uses NOAA MRMS radar-only 15-minute accumulations and the same two drainage zones as the hourly study. The cutoff is 30 minutes before the first target-aligned local-stage alarm. This gives cutoffs of 13:15 UTC for the July 24 storm and 07:30 UTC for the November 5 storm in 2024, both 45 minutes before the first observed 4 ft rise in 3 hours. The replay uses the latest radar frame with an archive upload at or before each issue time. S3 upload time is a proxy for when the project could have accessed the frame. The audit keeps the accumulation end and upload time in separate columns. [NOAA MRMS product table](https://www.nssl.noaa.gov/projects/mrms/operational/tables.php)

For each storm and zone, the control was selected using the strongest hourly rain available at issue time in the same holdout window, at least 24 hours from the observed event, with complete, valid stage comparisons and no qualifying rise from three hours before through two hours after the control cutoff. Ties favor the earliest issue time. [The case table](experiments/radar_15min_timing_cases.csv) records those cutoffs.

The audit screens each zone for at least 80% usable 15-minute rainfall at issue times in both three-hour lookbacks. It flags a distinct early burst if the storm's maximum available 15-minute accumulation reaches 1 mm and exceeds the paired rainy control's maximum. A burst in at least one zone for each storm would justify extending the matched Ridge comparison to this product. The 1 mm value is a screening criterion. Forecast warning thresholds, lead time, and false alarms require a separate matched model evaluation.

Use the Spring Branch stage and hourly radar inputs from the coverage study above. The download requires GDAL and uses the same USGS basin polygons.

```sh
radar=data/raw/mrms_radar
.venv/bin/python scripts/fetch_mrms_qpe.py --product RadarOnly_QPE_15M --workers 6 \
  --window 2024-07-24T09:45Z/2024-07-24T15:15Z --window 2024-07-23T09:45Z/2024-07-23T15:15Z \
  --window 2024-07-28T12:45Z/2024-07-28T18:15Z --window 2024-11-05T04:00Z/2024-11-05T09:30Z \
  --window 2024-11-08T14:45Z/2024-11-08T20:15Z --window 2024-11-02T20:45Z/2024-11-03T02:15Z \
  --out "$radar/quarter_hour_timing_cases.csv"
.venv/bin/python scripts/audit_mrms_early_signal.py --local data/raw/upstream_warning_pilot \
  --quarter-hour-radar "$radar/quarter_hour_timing_cases.csv" \
  --hourly-radar "$radar/hourly_local_radar_coverage.csv" \
  --out data/processed/radar_15min_timing_audit
```

`early_radar_summary.csv` reports coverage, peak available rainfall by cutoff, and when the first 1 mm burst became available on the replay clock. `early_radar_timeline.csv` and `early_radar_timeline.png` show the rainfall sequence and exclude after-cutoff data from the screen.

All 138 requested frames were archived and every screened issue time had usable radar in both zones. The largest available 15-minute basin average by cutoff was effectively 0 mm on July 24 and 0.69 mm on November 5. The paired controls had higher peaks in every zone, so neither storm passed the screen and the matched Ridge models were left as fitted in the hourly study. The strongest November hourly frame covered 03:00–04:00 UTC, before the 15-minute audit's 04:30 UTC lookback start. This two-storm result applies to the tested three-hour lookback and two basin averages.

### Ridge comparison with accumulated rainfall

Compare local-stage Ridge H, local stage with the latest one-hour radar frame, and local stage with 1-, 3-, and 6-hour rainfall in each drainage zone. The longer totals end at the same hour as the one-hour input and sum consecutive, non-overlapping hourly accumulations. That endpoint can be up to 75 minutes old. Every constituent frame must have arrived by the issue time and have usable zone coverage. A missing hour leaves the total missing for that zone. The existing feature pipeline supplies missingness indicators and all models issue and score on the same rows. The coverage table requires at least 80% usable radar in both zones at each duration in each partition.

Use the August and October 2021 samples and the May–June and July 2024 windows for training. Use November 2024 for validation and the four later June/July 2025–2026 windows for held-out scoring, including the intervening rainy and quiet hours within each window. These blocks were inspected in earlier studies, so the result is retrospective. Stage receipt times are simulated at 15 minutes when missing. For re-uploaded radar, the same 15-minute assumption applies to training only, and a reconstructed total uses consecutive reconstructed frames. Validation and test use archive radar timestamps.

```sh
.venv/bin/python scripts/run_upstream_ridge.py \
  --local data/raw/upstream_warning_pilot --local-and-radar-only \
  --fold-spec experiments/radar_history_folds.csv --simulated-delay-minutes 15 \
  --training-window 2021-08-01T06:00Z/2021-08-05T20:45Z \
  --training-window 2021-10-12T06:00Z/2021-10-15T20:45Z \
  --training-window 2024-05-29T06:00Z/2024-06-05T20:45Z \
  --training-window 2024-07-20T06:00Z/2024-07-29T20:45Z \
  --radar-rainfall data/raw/mrms_radar/hourly_local_radar_coverage.csv \
  --radar-history --radar-training-backfill-delay-minutes 15 --calibrate-ridge-warning \
  --out data/processed/radar_history_comparison
```

This reuses the stage and radar downloads from the preceding studies. Use `calibrated_event_leads.csv` for target-aligned lead, with 30 additional minutes measured against the local-stage model on events both models detect. Use `calibrated_warning_summary.csv` to check the corresponding misses and confirmed false alarms over the same exposure. Report newly detected events separately. Also check `event_leads.csv` and `warning_summary.csv` for the common fixed threshold of 4 ft in 3 hours, and `forecast_metrics.csv` for stage RMSE at all four horizons.

The run covered four rapid-rise events and 1,870 scorable warning issue times, including 404 with at least 1 mm of one-hour rainfall in either zone and an observed rise below 4 ft at the target. At the fixed threshold, all three models matched all four events at or after onset and recorded zero confirmed false alarms. No model gained 30 additional minutes. Validation selected the no-alarm option for both radar variants because none of their candidate thresholds produced a target-aligned early hit. Pooled 3 h stage RMSE was 2.812 ft for local stage and 2.803 ft with rainfall history. This difference is descriptive and the warning result applies to the four selected retrospective events.

### Earlier rapid-rise alerts

Run the accumulated-rainfall comparison above with `--allow-lower-ridge-thresholds --onset-warning` in place of `--calibrate-ridge-warning` and use `--out data/processed/early_warning_threshold_comparison`. The comparison includes the fixed local-stage Ridge H rule, the same Ridge forecasts with validation-selected thresholds, and class-weighted logistic models that score whether the observed rapid rise will begin within the next hour. The observed event definition stays at a rise of at least 4 ft in 3 hours.

The Ridge sweep adds candidate predicted rises from 1 to 3.5 ft in steps of 0.5 ft. It also calibrates a local-stage rule so the experiment can distinguish gains from changing the threshold from gains due to rainfall inputs. Both warning approaches choose thresholds on validation under the fixed Ridge model's budget for confirmed false-alarm episodes. For onset training, the four quarter-hours before the start of an event are positive and the issue-through-target observation window must be complete. At replay time forecast scores use the inputs available at issuance. Credit for an onset warning requires its own forecast window to contain the event start. The false-alarm counts use the existing episode matching rule across all methods.

At the validation-selected 2 ft threshold, the Ridge model with rainfall history gained 30 and 60 minutes on the two 2026 events and added one confirmed false-alarm episode across the four test windows. The calibrated local-stage Ridge also gained 30 minutes or more on those two events and added two false alarms. The local-stage onset classifier gained 45 and 60 minutes and added three false alarms. All three identified the June 2025 event 45 minutes ahead, where fixed Ridge lacked a target-aligned alert. None of these configurations matched the fixed baseline's zero confirmed false alarms over the 1,870 shared scorable issue times.

Read `calibrated_event_leads.csv` and `onset_warning_event_leads.csv` for target-aligned results. The corresponding summary files report the held-out false alarms, and the calibration files record the validation choices. The same 2024 development periods and four later, previously reviewed test windows support an exploratory comparison.

## Reproduction order (each experiment script is resumable)
Data: `scripts/fetch_meta.py`, `fetch_usgs.py --start 2007-10-02`, `build_era5_cells.py`, `fetch_openmeteo.py --dataset precip`, `fetch_ghcnd.py`, `build_gauge_rain.py`, `audit_phase0.py`, then `PYTHONPATH=src python scripts/build_flood_dataset.py` for the modelling table with the target class (below).
Since December 2026 the legacy USGS NWIS service (`waterservices.usgs.gov`) does not respond: `fetch_usgs.py` now reads the USGS Water Data API `continuous` collection and writes the same file layout as before; `fetch_meta.py` skips the three legacy items (site info, series catalogue, annual peaks), which only `audit_phase0.py` uses. `build_era5_cells.py` recreates the ERA5 cell list that no script used to produce and stops unless it equals the 13 Phase 0 cells.
Experiments: `run_phase1a.py` (and `--legacy --out reports/phase1a_original_strict`), `run_phase1b.py`, `run_phase1c_dl.py` then `eval_phase1c.py`, `run_phase1d_cv.py --stage dl` then `--stage classical` then `eval_phase1d.py`, `run_phase1e_window.py` then `eval_phase1e.py`, then `PYTHONPATH=src python scripts/run_onset_timing.py` (onset timing, saved predictions only) `PYTHONPATH=src python scripts/build_replay_dashboard.py` (replay dashboard) and `PYTHONPATH=src python scripts/build_evaluation_dashboard.py` (faculty dashboard).

## Flood dataset with a target class
`scripts/build_flood_dataset.py` writes `data/processed/guadalupe_08167500_15min_dataset.csv.gz`: every 15-minute row of the 2007-2026 record with stage, discharge, approval code, the causal hydrology (and ERA5 rain) features, the project split and the storm-cluster id. **`target_class` = 1 if the observed stage reaches at least 10 ft within the next hour, 0 if it stays below, empty if a missing reading makes it unknown**; the same label is given for 15 min, 30 min and 3 h (`flood_ge10ft_next_*`). 10 ft is the experimental threshold, not an official NWS stage. Most positive rows are already above 10 ft (`stage_ge10ft_now`), so evaluate warnings on the rows that are not. Class counts and cautions: `reports/flood_dataset/DATASET_CARD.md`.

## Optimizer and dropout options for the neural networks
`dl.train_run` and the hybrid accept Adagrad and a dropout ratio; the defaults (Adam, Transformer dropout 0.1, no dropout on the encoder summary) are those of every saved run, so all saved results stay reproducible.
```
PYTHONPATH=src .venv/bin/python scripts/run_phase1d_cv.py --stage dl --optimizer adagrad --lr 0.01 --dropout 0.2 --out reports/phase1d_adagrad
PYTHONPATH=src .venv/bin/python scripts/run_hybrid_h1.py --stage stability --optimizer adagrad --lr 0.01 --dropout 0.2 --out reports/hybrid_adagrad   # then select, main, ablate with the same flags
```
`--dropout` is applied to the GRU/LSTM encoder summary (both runners) and also inside the Transformer layers (hybrid). Adagrad usually needs a larger rate than Adam (PyTorch's default for it is 0.01). Any of these flags requires a new `--out`, so new runs are never mixed with or skipped because of the saved ones. A run with them is a new, exploratory experiment: write its protocol entry before running it, as for the earlier phases.

## Data sources and attribution
USGS NWIS and Water Data API (public domain); NOAA/NCEI GHCN-Daily and NLDI/NWPS (public); Open-Meteo ERA5 (CC BY 4.0, non-commercial free tier; cite Zippenfenig 2023, Open-Meteo.com Weather API, doi:10.5281/ZENODO.7970649; "Generated using Copernicus Climate Change Service information"). NLDAS-2 (NASA GES DISC) needs an Earthdata login and is not yet used. The folder is not under version control by default (see `ARTIFACTS.md` for what to keep and what is re-creatable).
