| subset                   | horizon   | model                        |   n_rows |   n_storm_groups |   rmse_ft |   rmse_ci_lo |   rmse_ci_hi |   rmse_sd_across_seeds |    mae_ft |
|:-------------------------|:----------|:-----------------------------|---------:|-----------------:|----------:|-------------:|-------------:|-----------------------:|----------:|
| all                      | 15m       | hybrid (3 seeds)             |   502382 |              837 |  0.020894 |     0.014926 |     0.02635  |             0.00034419 | 0.0040853 |
| all                      | 15m       | GRU 24 h (3 seeds, Phase 1E) |   502382 |              837 |  0.020759 |     0.014682 |     0.02633  |             0.00016358 | 0.0040219 |
| all                      | 15m       | ridge H                      |   502382 |              837 |  0.020243 |   nan        |   nan        |           nan          | 0.0047116 |
| all                      | 15m       | damped trend                 |   502382 |              837 |  0.020808 |   nan        |   nan        |           nan          | 0.0047703 |
| all                      | 15m       | XGBoost H                    |   502382 |              837 |  0.020877 |   nan        |   nan        |           nan          | 0.0038997 |
| all                      | 15m       | LSTM 24 h (Phase 1D, seed 0) |   502382 |              837 |  0.021216 |   nan        |   nan        |           nan          | 0.0039646 |
| all                      | 30m       | hybrid (3 seeds)             |   502161 |              837 |  0.039082 |     0.028913 |     0.048731 |             0.00069154 | 0.00581   |
| all                      | 30m       | GRU 24 h (3 seeds, Phase 1E) |   502161 |              837 |  0.038632 |     0.028417 |     0.048167 |             0.00073219 | 0.0056758 |
| all                      | 30m       | ridge H                      |   502161 |              837 |  0.037293 |   nan        |   nan        |           nan          | 0.0073817 |
| all                      | 30m       | damped trend                 |   502161 |              837 |  0.038701 |   nan        |   nan        |           nan          | 0.0075607 |
| all                      | 30m       | XGBoost H                    |   502161 |              837 |  0.039772 |   nan        |   nan        |           nan          | 0.0056952 |
| all                      | 30m       | LSTM 24 h (Phase 1D, seed 0) |   502161 |              837 |  0.039234 |   nan        |   nan        |           nan          | 0.005784  |
| all                      | 1h        | hybrid (3 seeds)             |   501803 |              837 |  0.080768 |     0.060812 |     0.09937  |             0.00085187 | 0.010035  |
| all                      | 1h        | GRU 24 h (3 seeds, Phase 1E) |   501803 |              837 |  0.080325 |     0.059742 |     0.099147 |             0.0015348  | 0.0096961 |
| all                      | 1h        | ridge H                      |   501803 |              837 |  0.078434 |   nan        |   nan        |           nan          | 0.012956  |
| all                      | 1h        | damped trend                 |   501803 |              837 |  0.082592 |   nan        |   nan        |           nan          | 0.012963  |
| all                      | 1h        | XGBoost H                    |   501803 |              837 |  0.083192 |   nan        |   nan        |           nan          | 0.0098634 |
| all                      | 1h        | LSTM 24 h (Phase 1D, seed 0) |   501803 |              837 |  0.080596 |   nan        |   nan        |           nan          | 0.010726  |
| all                      | 3h        | hybrid (3 seeds)             |   500393 |              835 |  0.25657  |     0.18889  |     0.31913  |             0.0014712  | 0.029029  |
| all                      | 3h        | GRU 24 h (3 seeds, Phase 1E) |   500393 |              835 |  0.25725  |     0.18899  |     0.32114  |             0.0017639  | 0.028762  |
| all                      | 3h        | ridge H                      |   500393 |              835 |  0.25553  |   nan        |   nan        |           nan          | 0.034667  |
| all                      | 3h        | damped trend                 |   500393 |              835 |  0.26501  |   nan        |   nan        |           nan          | 0.035198  |
| all                      | 3h        | XGBoost H                    |   500393 |              835 |  0.26078  |   nan        |   nan        |           nan          | 0.028393  |
| all                      | 3h        | LSTM 24 h (Phase 1D, seed 0) |   500393 |              835 |  0.25652  |   nan        |   nan        |           nan          | 0.031421  |
| flood_windows_10ft       | 15m       | hybrid (3 seeds)             |     1552 |               27 |  0.28925  |     0.19357  |     0.41999  |             0.0044743  | 0.11023   |
| flood_windows_10ft       | 15m       | GRU 24 h (3 seeds, Phase 1E) |     1552 |               27 |  0.28876  |     0.1923   |     0.42141  |             0.0038578  | 0.11011   |
| flood_windows_10ft       | 15m       | ridge H                      |     1552 |               27 |  0.25072  |   nan        |   nan        |           nan          | 0.099067  |
| flood_windows_10ft       | 15m       | damped trend                 |     1552 |               27 |  0.25382  |   nan        |   nan        |           nan          | 0.10046   |
| flood_windows_10ft       | 15m       | XGBoost H                    |     1552 |               27 |  0.27724  |   nan        |   nan        |           nan          | 0.10961   |
| flood_windows_10ft       | 15m       | LSTM 24 h (Phase 1D, seed 0) |     1552 |               27 |  0.29031  |   nan        |   nan        |           nan          | 0.10948   |
| flood_windows_10ft       | 30m       | hybrid (3 seeds)             |     1552 |               27 |  0.57085  |     0.40533  |     0.80763  |             0.01162    | 0.22551   |
| flood_windows_10ft       | 30m       | GRU 24 h (3 seeds, Phase 1E) |     1552 |               27 |  0.5629   |     0.40012  |     0.80115  |             0.016544   | 0.2218    |
| flood_windows_10ft       | 30m       | ridge H                      |     1552 |               27 |  0.49748  |   nan        |   nan        |           nan          | 0.20415   |
| flood_windows_10ft       | 30m       | damped trend                 |     1552 |               27 |  0.49739  |   nan        |   nan        |           nan          | 0.20226   |
| flood_windows_10ft       | 30m       | XGBoost H                    |     1552 |               27 |  0.55419  |   nan        |   nan        |           nan          | 0.22367   |
| flood_windows_10ft       | 30m       | LSTM 24 h (Phase 1D, seed 0) |     1552 |               27 |  0.56594  |   nan        |   nan        |           nan          | 0.21983   |
| flood_windows_10ft       | 1h        | hybrid (3 seeds)             |     1552 |               27 |  1.2126   |     0.89304  |     1.6791   |             0.012743   | 0.52095   |
| flood_windows_10ft       | 1h        | GRU 24 h (3 seeds, Phase 1E) |     1552 |               27 |  1.1994   |     0.87923  |     1.6755   |             0.032278   | 0.51526   |
| flood_windows_10ft       | 1h        | ridge H                      |     1552 |               27 |  1.1111   |   nan        |   nan        |           nan          | 0.49354   |
| flood_windows_10ft       | 1h        | damped trend                 |     1552 |               27 |  1.1567   |   nan        |   nan        |           nan          | 0.5097    |
| flood_windows_10ft       | 1h        | XGBoost H                    |     1552 |               27 |  1.2019   |   nan        |   nan        |           nan          | 0.52019   |
| flood_windows_10ft       | 1h        | LSTM 24 h (Phase 1D, seed 0) |     1552 |               27 |  1.1978   |   nan        |   nan        |           nan          | 0.50808   |
| flood_windows_10ft       | 3h        | hybrid (3 seeds)             |     1552 |               27 |  4.0871   |     3.1541   |     5.3064   |             0.039197   | 2.1551    |
| flood_windows_10ft       | 3h        | GRU 24 h (3 seeds, Phase 1E) |     1552 |               27 |  4.0746   |     3.1694   |     5.2992   |             0.046221   | 2.1475    |
| flood_windows_10ft       | 3h        | ridge H                      |     1552 |               27 |  3.9601   |   nan        |   nan        |           nan          | 2.1212    |
| flood_windows_10ft       | 3h        | damped trend                 |     1552 |               27 |  4.0172   |   nan        |   nan        |           nan          | 2.1403    |
| flood_windows_10ft       | 3h        | XGBoost H                    |     1552 |               27 |  4.0657   |   nan        |   nan        |           nan          | 2.1548    |
| flood_windows_10ft       | 3h        | LSTM 24 h (Phase 1D, seed 0) |     1552 |               27 |  4.0908   |   nan        |   nan        |           nan          | 2.1375    |
| flood_windows_rise4      | 15m       | hybrid (3 seeds)             |     1034 |               39 |  0.36777  |     0.26048  |     0.48466  |             0.0064509  | 0.17068   |
| flood_windows_rise4      | 15m       | GRU 24 h (3 seeds, Phase 1E) |     1034 |               39 |  0.3667   |     0.25804  |     0.48647  |             0.0044774  | 0.17006   |
| flood_windows_rise4      | 15m       | ridge H                      |     1034 |               39 |  0.32279  |   nan        |   nan        |           nan          | 0.15265   |
| flood_windows_rise4      | 15m       | damped trend                 |     1034 |               39 |  0.32494  |   nan        |   nan        |           nan          | 0.15524   |
| flood_windows_rise4      | 15m       | XGBoost H                    |     1034 |               39 |  0.35239  |   nan        |   nan        |           nan          | 0.16777   |
| flood_windows_rise4      | 15m       | LSTM 24 h (Phase 1D, seed 0) |     1034 |               39 |  0.3732   |   nan        |   nan        |           nan          | 0.17292   |
| flood_windows_rise4      | 30m       | hybrid (3 seeds)             |     1034 |               39 |  0.73313  |     0.55705  |     0.92918  |             0.016406   | 0.36218   |
| flood_windows_rise4      | 30m       | GRU 24 h (3 seeds, Phase 1E) |     1034 |               39 |  0.72304  |     0.54505  |     0.92669  |             0.0198     | 0.35494   |
| flood_windows_rise4      | 30m       | ridge H                      |     1034 |               39 |  0.65037  |   nan        |   nan        |           nan          | 0.32795   |
| flood_windows_rise4      | 30m       | damped trend                 |     1034 |               39 |  0.65953  |   nan        |   nan        |           nan          | 0.3332    |
| flood_windows_rise4      | 30m       | XGBoost H                    |     1034 |               39 |  0.71527  |   nan        |   nan        |           nan          | 0.35567   |
| flood_windows_rise4      | 30m       | LSTM 24 h (Phase 1D, seed 0) |     1034 |               39 |  0.7316   |   nan        |   nan        |           nan          | 0.35506   |
| flood_windows_rise4      | 1h        | hybrid (3 seeds)             |     1034 |               39 |  1.5577   |     1.2286   |     1.9127   |             0.018665   | 0.84757   |
| flood_windows_rise4      | 1h        | GRU 24 h (3 seeds, Phase 1E) |     1034 |               39 |  1.5398   |     1.1969   |     1.9211   |             0.038351   | 0.83207   |
| flood_windows_rise4      | 1h        | ridge H                      |     1034 |               39 |  1.4535   |   nan        |   nan        |           nan          | 0.80875   |
| flood_windows_rise4      | 1h        | damped trend                 |     1034 |               39 |  1.5242   |   nan        |   nan        |           nan          | 0.8562    |
| flood_windows_rise4      | 1h        | XGBoost H                    |     1034 |               39 |  1.5597   |   nan        |   nan        |           nan          | 0.85361   |
| flood_windows_rise4      | 1h        | LSTM 24 h (Phase 1D, seed 0) |     1034 |               39 |  1.5421   |   nan        |   nan        |           nan          | 0.82151   |
| flood_windows_rise4      | 3h        | hybrid (3 seeds)             |     1034 |               39 |  5.1213   |     4.2313   |     5.9428   |             0.051159   | 3.3758    |
| flood_windows_rise4      | 3h        | GRU 24 h (3 seeds, Phase 1E) |     1034 |               39 |  5.099    |     4.1838   |     5.9456   |             0.056038   | 3.3442    |
| flood_windows_rise4      | 3h        | ridge H                      |     1034 |               39 |  5.0125   |   nan        |   nan        |           nan          | 3.3622    |
| flood_windows_rise4      | 3h        | damped trend                 |     1034 |               39 |  5.1103   |   nan        |   nan        |           nan          | 3.446     |
| flood_windows_rise4      | 3h        | XGBoost H                    |     1034 |               39 |  5.1381   |   nan        |   nan        |           nan          | 3.4061    |
| flood_windows_rise4      | 3h        | LSTM 24 h (Phase 1D, seed 0) |     1034 |               39 |  5.1235   |   nan        |   nan        |           nan          | 3.3306    |
| rising_rows_d1h_ge_0.5ft | 15m       | hybrid (3 seeds)             |      947 |              119 |  0.38178  |     0.27631  |     0.47745  |             0.0062014  | 0.19576   |
| rising_rows_d1h_ge_0.5ft | 15m       | GRU 24 h (3 seeds, Phase 1E) |      947 |              119 |  0.37938  |     0.27146  |     0.47772  |             0.0041339  | 0.19261   |
| rising_rows_d1h_ge_0.5ft | 15m       | ridge H                      |      947 |              119 |  0.33674  |   nan        |   nan        |           nan          | 0.18815   |
| rising_rows_d1h_ge_0.5ft | 15m       | damped trend                 |      947 |              119 |  0.33574  |   nan        |   nan        |           nan          | 0.17979   |
| rising_rows_d1h_ge_0.5ft | 15m       | XGBoost H                    |      947 |              119 |  0.36467  |   nan        |   nan        |           nan          | 0.19493   |
| rising_rows_d1h_ge_0.5ft | 15m       | LSTM 24 h (Phase 1D, seed 0) |      947 |              119 |  0.38642  |   nan        |   nan        |           nan          | 0.19689   |
| rising_rows_d1h_ge_0.5ft | 30m       | hybrid (3 seeds)             |      947 |              119 |  0.72085  |     0.53802  |     0.88656  |             0.016877   | 0.39178   |
| rising_rows_d1h_ge_0.5ft | 30m       | GRU 24 h (3 seeds, Phase 1E) |      947 |              119 |  0.7091   |     0.52385  |     0.88069  |             0.021671   | 0.38281   |
| rising_rows_d1h_ge_0.5ft | 30m       | ridge H                      |      947 |              119 |  0.63128  |   nan        |   nan        |           nan          | 0.37328   |
| rising_rows_d1h_ge_0.5ft | 30m       | damped trend                 |      947 |              119 |  0.63845  |   nan        |   nan        |           nan          | 0.36433   |
| rising_rows_d1h_ge_0.5ft | 30m       | XGBoost H                    |      947 |              119 |  0.7022   |   nan        |   nan        |           nan          | 0.39438   |
| rising_rows_d1h_ge_0.5ft | 30m       | LSTM 24 h (Phase 1D, seed 0) |      947 |              119 |  0.71453  |   nan        |   nan        |           nan          | 0.37703   |
| rising_rows_d1h_ge_0.5ft | 1h        | hybrid (3 seeds)             |      947 |              119 |  1.4252   |     1.0568   |     1.7416   |             0.020893   | 0.81942   |
| rising_rows_d1h_ge_0.5ft | 1h        | GRU 24 h (3 seeds, Phase 1E) |      947 |              119 |  1.4086   |     1.0347   |     1.7373   |             0.046803   | 0.81112   |
| rising_rows_d1h_ge_0.5ft | 1h        | ridge H                      |      947 |              119 |  1.3041   |   nan        |   nan        |           nan          | 0.81722   |
| rising_rows_d1h_ge_0.5ft | 1h        | damped trend                 |      947 |              119 |  1.3722   |   nan        |   nan        |           nan          | 0.82329   |
| rising_rows_d1h_ge_0.5ft | 1h        | XGBoost H                    |      947 |              119 |  1.438    |   nan        |   nan        |           nan          | 0.8625    |
| rising_rows_d1h_ge_0.5ft | 1h        | LSTM 24 h (Phase 1D, seed 0) |      947 |              119 |  1.4019   |   nan        |   nan        |           nan          | 0.79427   |
| rising_rows_d1h_ge_0.5ft | 3h        | hybrid (3 seeds)             |      947 |              119 |  4.0544   |     2.8906   |     4.8988   |             0.057042   | 2.3877    |
| rising_rows_d1h_ge_0.5ft | 3h        | GRU 24 h (3 seeds, Phase 1E) |      947 |              119 |  4.0303   |     2.8728   |     4.8691   |             0.078905   | 2.378     |
| rising_rows_d1h_ge_0.5ft | 3h        | ridge H                      |      947 |              119 |  3.8784   |   nan        |   nan        |           nan          | 2.4325    |
| rising_rows_d1h_ge_0.5ft | 3h        | damped trend                 |      947 |              119 |  3.9519   |   nan        |   nan        |           nan          | 2.3986    |
| rising_rows_d1h_ge_0.5ft | 3h        | XGBoost H                    |      947 |              119 |  4.0383   |   nan        |   nan        |           nan          | 2.4293    |
| rising_rows_d1h_ge_0.5ft | 3h        | LSTM 24 h (Phase 1D, seed 0) |      947 |              119 |  4.0336   |   nan        |   nan        |           nan          | 2.3257    |