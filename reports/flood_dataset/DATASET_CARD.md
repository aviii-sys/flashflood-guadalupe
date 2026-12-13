# Dataset card: USGS 08167500 15-minute table with a flood target class

Built by `scripts/build_flood_dataset.py` into `data/processed/guadalupe_08167500_15min_dataset.csv.gz` (not tracked by git; re-create it with the fetch scripts and this script).

## Source
- Stage (00065, ft) and discharge (00060, ft3/s): USGS Water Data API `continuous` collection via `scripts/fetch_usgs.py`. Recent values are provisional (`provisional` = 1) and may be revised by USGS.
- Rainfall: ERA5 basin mean (Open-Meteo), hourly, label = end of hour; available to 2026-12-07 23:45:00+00:00; reanalysis with ~5 days latency, so retrospective only.
- Period: 2007-10-02 05:00:00+00:00 to 2026-12-13 07:00:00+00:00 UTC, 673,161 regular 15-minute rows; stage observed (valid) on 97.1% of them.

## Target class
`target_class` = `flood_ge10ft_next_1h`: **1** if the observed stage reaches **>= 10 ft at any time in the next hour** (t, t + 1 h], **0** if all four readings in that hour are observed and below 10 ft, empty if a reading is missing and none of the observed ones reach 10 ft.
The same label is given for 15 min, 30 min and 3 h. 10 ft is the project's experimental threshold, well below the official NWS action stage (25 ft); it is not an official flood category.

The record contains 20 separate >= 10 ft episodes (merged when < 24 h apart) in 16 storm clusters (of 78 storm clusters of any size). The class is rare and the positives come in long runs from a few storms, so the effective sample size is the number of storms, not the number of rows.

| Split | Rows | Labelled | Positive | Positive rate | Positive but not yet flooding at t | Storm clusters with a positive |
|---|---|---|---|---|---|---|
| train | 359,392 | 356,855 | 890 | 0.249% | 55 | 7 |
| val | 140,244 | 139,639 | 182 | 0.130% | 20 | 5 |
| test | 173,501 | 173,151 | 401 | 0.232% | 20 | 4 |
| all | 673,161 | 669,669 | 1,473 | 0.220% | 95 | 16 |

Splits are the project's chronological split (validation from 2018-01-01 00:00, test from 2022-01-01 00:00 UTC, boundaries moved outside storm clusters; `purge` rows sit in the 3 h before the validation start).

## Official danger levels (NWS flood categories)
The National Weather Service sets fixed stages for this gauge (SRGT2); crossing one means that flood category is reached. Source: `data/raw/meta/nws_gauge.json` (NWPS API).

| Category | Stage (ft) | 15-min readings at or above | Separate episodes (merged < 24 h) |
|---|---|---|---|
| action | 25 | 219 | 6 |
| minor | 30 | 92 | 4 |
| moderate | 36 | 8 | 1 |
| major | 39 | 0 | 0 |

Highest reading in the table: 36.75 ft at 2026-07-17 05:30:00+00:00 UTC. Columns: `nws_category_now` (no_flooding / action / minor / moderate / major), `above_action_25ft_now`, `above_flood_stage_30ft_now` (state at t, NOT targets) and `reaches_action_25ft_next_1h`, `reaches_flood_stage_30ft_next_1h` (labels built like `target_class`, from the next hour).
These official levels are crossed in only a handful of storms, too few to train or evaluate a model on, which is why `target_class` uses the experimental 10 ft level.

## Cautions
- **Most positives are trivial.** Where the river is already >= 10 ft at t, persistence predicts the label. The column `positive but not yet flooding` counts the rows that need a real warning; evaluate on those separately.
- **Do not use the target columns, or anything computed from future rows, as features.** All feature columns use data up to t only.
- **Do not split rows at random.** Use `split`, or group by `storm_cluster_id`; neighbouring 15-minute rows of one storm are almost identical.
- The 2022+ test period has already been inspected in this project, so results on it are exploratory, not confirmatory.

Full class counts per horizon and split: `class_balance.csv`; column list: `columns.csv`.
