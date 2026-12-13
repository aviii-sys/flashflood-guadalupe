| subset                   | horizon   | comparator                                   |   fold |   n_rows |   rmse_hybrid |   rmse_comparator |   diff_hybrid_minus_comparator |
|:-------------------------|:----------|:---------------------------------------------|-------:|---------:|--------------:|------------------:|-------------------------------:|
| all                      | 15m       | matched GRU 24 h (Phase 1E, same seed index) |      1 |   105051 |      0.021458 |          0.020631 |                     0.00082645 |
| all                      | 15m       | matched GRU 24 h (Phase 1E, same seed index) |      2 |    35036 |      0.045792 |          0.046645 |                    -0.0008536  |
| all                      | 15m       | matched GRU 24 h (Phase 1E, same seed index) |      3 |    70027 |      0.016881 |          0.01732  |                    -0.00043933 |
| all                      | 15m       | matched GRU 24 h (Phase 1E, same seed index) |      4 |    69753 |      0.014377 |          0.014456 |                    -7.9261e-05 |
| all                      | 15m       | matched GRU 24 h (Phase 1E, same seed index) |      5 |   157062 |      0.011085 |          0.010801 |                     0.00028452 |
| all                      | 15m       | matched GRU 24 h (Phase 1E, same seed index) |      6 |    65453 |      0.025871 |          0.025222 |                     0.00064898 |
| all                      | 15m       | ridge H                                      |      1 |   105051 |      0.021458 |          0.019793 |                     0.0016648  |
| all                      | 15m       | ridge H                                      |      2 |    35036 |      0.045792 |          0.040271 |                     0.0055204  |
| all                      | 15m       | ridge H                                      |      3 |    70027 |      0.016881 |          0.018223 |                    -0.0013417  |
| all                      | 15m       | ridge H                                      |      4 |    69753 |      0.014377 |          0.015867 |                    -0.0014905  |
| all                      | 15m       | ridge H                                      |      5 |   157062 |      0.011085 |          0.012374 |                    -0.0012892  |
| all                      | 15m       | ridge H                                      |      6 |    65453 |      0.025871 |          0.025637 |                     0.00023418 |
| all                      | 15m       | damped trend                                 |      1 |   105051 |      0.021458 |          0.020514 |                     0.00094403 |
| all                      | 15m       | damped trend                                 |      2 |    35036 |      0.045792 |          0.043934 |                     0.0018581  |
| all                      | 15m       | damped trend                                 |      3 |    70027 |      0.016881 |          0.018094 |                    -0.0012124  |
| all                      | 15m       | damped trend                                 |      4 |    69753 |      0.014377 |          0.016438 |                    -0.002061   |
| all                      | 15m       | damped trend                                 |      5 |   157062 |      0.011085 |          0.011538 |                    -0.00045294 |
| all                      | 15m       | damped trend                                 |      6 |    65453 |      0.025871 |          0.025632 |                     0.00023925 |
| all                      | 15m       | XGBoost H                                    |      1 |   105051 |      0.021458 |          0.020218 |                     0.0012397  |
| all                      | 15m       | XGBoost H                                    |      2 |    35036 |      0.045792 |          0.046344 |                    -0.00055209 |
| all                      | 15m       | XGBoost H                                    |      3 |    70027 |      0.016881 |          0.016827 |                     5.4528e-05 |
| all                      | 15m       | XGBoost H                                    |      4 |    69753 |      0.014377 |          0.015144 |                    -0.00076739 |
| all                      | 15m       | XGBoost H                                    |      5 |   157062 |      0.011085 |          0.011205 |                    -0.0001197  |
| all                      | 15m       | XGBoost H                                    |      6 |    65453 |      0.025871 |          0.026289 |                    -0.00041757 |
| all                      | 15m       | LSTM 24 h (Phase 1D, seed 0)                 |      1 |   105051 |      0.021458 |          0.022833 |                    -0.0013757  |
| all                      | 15m       | LSTM 24 h (Phase 1D, seed 0)                 |      2 |    35036 |      0.045792 |          0.046721 |                    -0.00092951 |
| all                      | 15m       | LSTM 24 h (Phase 1D, seed 0)                 |      3 |    70027 |      0.016881 |          0.015983 |                     0.00089771 |
| all                      | 15m       | LSTM 24 h (Phase 1D, seed 0)                 |      4 |    69753 |      0.014377 |          0.014296 |                     8.0969e-05 |
| all                      | 15m       | LSTM 24 h (Phase 1D, seed 0)                 |      5 |   157062 |      0.011085 |          0.01099  |                     9.5495e-05 |
| all                      | 15m       | LSTM 24 h (Phase 1D, seed 0)                 |      6 |    65453 |      0.025871 |          0.025861 |                     1.0433e-05 |
| all                      | 30m       | matched GRU 24 h (Phase 1E, same seed index) |      1 |   105043 |      0.039021 |          0.037447 |                     0.0015733  |
| all                      | 30m       | matched GRU 24 h (Phase 1E, same seed index) |      2 |    35036 |      0.08112  |          0.082251 |                    -0.0011305  |
| all                      | 30m       | matched GRU 24 h (Phase 1E, same seed index) |      3 |    70015 |      0.029498 |          0.030437 |                    -0.00093832 |
| all                      | 30m       | matched GRU 24 h (Phase 1E, same seed index) |      4 |    69739 |      0.027086 |          0.027158 |                    -7.1409e-05 |
| all                      | 30m       | matched GRU 24 h (Phase 1E, same seed index) |      5 |   156879 |      0.022989 |          0.022724 |                     0.00026508 |
| all                      | 30m       | matched GRU 24 h (Phase 1E, same seed index) |      6 |    65449 |      0.052663 |          0.050638 |                     0.0020246  |
| all                      | 30m       | ridge H                                      |      1 |   105043 |      0.039021 |          0.036488 |                     0.002533   |
| all                      | 30m       | ridge H                                      |      2 |    35036 |      0.08112  |          0.067705 |                     0.013415   |
| all                      | 30m       | ridge H                                      |      3 |    70015 |      0.029498 |          0.031459 |                    -0.0019608  |
| all                      | 30m       | ridge H                                      |      4 |    69739 |      0.027086 |          0.029676 |                    -0.0025898  |
| all                      | 30m       | ridge H                                      |      5 |   156879 |      0.022989 |          0.024834 |                    -0.0018454  |
| all                      | 30m       | ridge H                                      |      6 |    65449 |      0.052663 |          0.051037 |                     0.001626   |
| all                      | 30m       | damped trend                                 |      1 |   105043 |      0.039021 |          0.040826 |                    -0.0018053  |
| all                      | 30m       | damped trend                                 |      2 |    35036 |      0.08112  |          0.073268 |                     0.007852   |
| all                      | 30m       | damped trend                                 |      3 |    70015 |      0.029498 |          0.03158  |                    -0.0020812  |
| all                      | 30m       | damped trend                                 |      4 |    69739 |      0.027086 |          0.03005  |                    -0.0029634  |
| all                      | 30m       | damped trend                                 |      5 |   156879 |      0.022989 |          0.023688 |                    -0.00069922 |
| all                      | 30m       | damped trend                                 |      6 |    65449 |      0.052663 |          0.050682 |                     0.0019804  |
| all                      | 30m       | XGBoost H                                    |      1 |   105043 |      0.039021 |          0.038008 |                     0.0010131  |
| all                      | 30m       | XGBoost H                                    |      2 |    35036 |      0.08112  |          0.085428 |                    -0.0043073  |
| all                      | 30m       | XGBoost H                                    |      3 |    70015 |      0.029498 |          0.02926  |                     0.00023844 |
| all                      | 30m       | XGBoost H                                    |      4 |    69739 |      0.027086 |          0.029161 |                    -0.0020745  |
| all                      | 30m       | XGBoost H                                    |      5 |   156879 |      0.022989 |          0.023765 |                    -0.00077671 |
| all                      | 30m       | XGBoost H                                    |      6 |    65449 |      0.052663 |          0.052305 |                     0.00035777 |
| all                      | 30m       | LSTM 24 h (Phase 1D, seed 0)                 |      1 |   105043 |      0.039021 |          0.041024 |                    -0.0020034  |
| all                      | 30m       | LSTM 24 h (Phase 1D, seed 0)                 |      2 |    35036 |      0.08112  |          0.083806 |                    -0.0026861  |
| all                      | 30m       | LSTM 24 h (Phase 1D, seed 0)                 |      3 |    70015 |      0.029498 |          0.028051 |                     0.0014478  |
| all                      | 30m       | LSTM 24 h (Phase 1D, seed 0)                 |      4 |    69739 |      0.027086 |          0.026592 |                     0.00049435 |
| all                      | 30m       | LSTM 24 h (Phase 1D, seed 0)                 |      5 |   156879 |      0.022989 |          0.022656 |                     0.00033271 |
| all                      | 30m       | LSTM 24 h (Phase 1D, seed 0)                 |      6 |    65449 |      0.052663 |          0.050238 |                     0.0024249  |
| all                      | 1h        | matched GRU 24 h (Phase 1E, same seed index) |      1 |   105029 |      0.073648 |          0.071367 |                     0.0022808  |
| all                      | 1h        | matched GRU 24 h (Phase 1E, same seed index) |      2 |    35036 |      0.16517  |          0.17024  |                    -0.0050704  |
| all                      | 1h        | matched GRU 24 h (Phase 1E, same seed index) |      3 |    69999 |      0.063269 |          0.065963 |                    -0.0026935  |
| all                      | 1h        | matched GRU 24 h (Phase 1E, same seed index) |      4 |    69727 |      0.055218 |          0.056114 |                    -0.00089606 |
| all                      | 1h        | matched GRU 24 h (Phase 1E, same seed index) |      5 |   156571 |      0.050462 |          0.05082  |                    -0.00035787 |
| all                      | 1h        | matched GRU 24 h (Phase 1E, same seed index) |      6 |    65441 |      0.1144   |          0.10768  |                     0.0067214  |
| all                      | 1h        | ridge H                                      |      1 |   105029 |      0.073648 |          0.074339 |                    -0.00069124 |
| all                      | 1h        | ridge H                                      |      2 |    35036 |      0.16517  |          0.14259  |                     0.022584   |
| all                      | 1h        | ridge H                                      |      3 |    69999 |      0.063269 |          0.067413 |                    -0.0041434  |
| all                      | 1h        | ridge H                                      |      4 |    69727 |      0.055218 |          0.061156 |                    -0.0059385  |
| all                      | 1h        | ridge H                                      |      5 |   156571 |      0.050462 |          0.05332  |                    -0.0028583  |
| all                      | 1h        | ridge H                                      |      6 |    65441 |      0.1144   |          0.10849  |                     0.0059123  |
| all                      | 1h        | damped trend                                 |      1 |   105029 |      0.073648 |          0.079331 |                    -0.0056829  |
| all                      | 1h        | damped trend                                 |      2 |    35036 |      0.16517  |          0.15622  |                     0.0089576  |
| all                      | 1h        | damped trend                                 |      3 |    69999 |      0.063269 |          0.063851 |                    -0.00058157 |
| all                      | 1h        | damped trend                                 |      4 |    69727 |      0.055218 |          0.062051 |                    -0.0068339  |
| all                      | 1h        | damped trend                                 |      5 |   156571 |      0.050462 |          0.05284  |                    -0.0023784  |
| all                      | 1h        | damped trend                                 |      6 |    65441 |      0.1144   |          0.11831  |                    -0.0039127  |
| all                      | 1h        | XGBoost H                                    |      1 |   105029 |      0.073648 |          0.07475  |                    -0.0011024  |
| all                      | 1h        | XGBoost H                                    |      2 |    35036 |      0.16517  |          0.17642  |                    -0.011247   |
| all                      | 1h        | XGBoost H                                    |      3 |    69999 |      0.063269 |          0.064724 |                    -0.001455   |
| all                      | 1h        | XGBoost H                                    |      4 |    69727 |      0.055218 |          0.060217 |                    -0.0049997  |
| all                      | 1h        | XGBoost H                                    |      5 |   156571 |      0.050462 |          0.050655 |                    -0.00019271 |
| all                      | 1h        | XGBoost H                                    |      6 |    65441 |      0.1144   |          0.11382  |                     0.00058008 |
| all                      | 1h        | LSTM 24 h (Phase 1D, seed 0)                 |      1 |   105029 |      0.073648 |          0.076402 |                    -0.0027545  |
| all                      | 1h        | LSTM 24 h (Phase 1D, seed 0)                 |      2 |    35036 |      0.16517  |          0.17036  |                    -0.0051893  |
| all                      | 1h        | LSTM 24 h (Phase 1D, seed 0)                 |      3 |    69999 |      0.063269 |          0.060264 |                     0.0030056  |
| all                      | 1h        | LSTM 24 h (Phase 1D, seed 0)                 |      4 |    69727 |      0.055218 |          0.054981 |                     0.00023609 |
| all                      | 1h        | LSTM 24 h (Phase 1D, seed 0)                 |      5 |   156571 |      0.050462 |          0.050169 |                     0.00029281 |
| all                      | 1h        | LSTM 24 h (Phase 1D, seed 0)                 |      6 |    65441 |      0.1144   |          0.10851  |                     0.0058891  |
| all                      | 3h        | matched GRU 24 h (Phase 1E, same seed index) |      1 |   105019 |      0.17743  |          0.17548  |                     0.0019578  |
| all                      | 3h        | matched GRU 24 h (Phase 1E, same seed index) |      2 |    35036 |      0.5299   |          0.54692  |                    -0.017023   |
| all                      | 3h        | matched GRU 24 h (Phase 1E, same seed index) |      3 |    69968 |      0.224    |          0.23359  |                    -0.0095859  |
| all                      | 3h        | matched GRU 24 h (Phase 1E, same seed index) |      4 |    69691 |      0.18941  |          0.19031  |                    -0.00089314 |
| all                      | 3h        | matched GRU 24 h (Phase 1E, same seed index) |      5 |   155254 |      0.15625  |          0.15777  |                    -0.0015244  |
| all                      | 3h        | matched GRU 24 h (Phase 1E, same seed index) |      6 |    65425 |      0.39086  |          0.37487  |                     0.015998   |
| all                      | 3h        | ridge H                                      |      1 |   105019 |      0.17743  |          0.19969  |                    -0.022259   |
| all                      | 3h        | ridge H                                      |      2 |    35036 |      0.5299   |          0.51359  |                     0.016304   |
| all                      | 3h        | ridge H                                      |      3 |    69968 |      0.224    |          0.2309   |                    -0.0068952  |
| all                      | 3h        | ridge H                                      |      4 |    69691 |      0.18941  |          0.20128  |                    -0.011869   |
| all                      | 3h        | ridge H                                      |      5 |   155254 |      0.15625  |          0.15767  |                    -0.0014214  |
| all                      | 3h        | ridge H                                      |      6 |    65425 |      0.39086  |          0.36737  |                     0.02349    |
| all                      | 3h        | damped trend                                 |      1 |   105019 |      0.17743  |          0.19542  |                    -0.017982   |
| all                      | 3h        | damped trend                                 |      2 |    35036 |      0.5299   |          0.53666  |                    -0.0067645  |
| all                      | 3h        | damped trend                                 |      3 |    69968 |      0.224    |          0.21621  |                     0.0077936  |
| all                      | 3h        | damped trend                                 |      4 |    69691 |      0.18941  |          0.19828  |                    -0.0088646  |
| all                      | 3h        | damped trend                                 |      5 |   155254 |      0.15625  |          0.16654  |                    -0.01029    |
| all                      | 3h        | damped trend                                 |      6 |    65425 |      0.39086  |          0.40491  |                    -0.014041   |
| all                      | 3h        | XGBoost H                                    |      1 |   105019 |      0.17743  |          0.19555  |                    -0.018119   |
| all                      | 3h        | XGBoost H                                    |      2 |    35036 |      0.5299   |          0.55015  |                    -0.020251   |
| all                      | 3h        | XGBoost H                                    |      3 |    69968 |      0.224    |          0.2373   |                    -0.013297   |
| all                      | 3h        | XGBoost H                                    |      4 |    69691 |      0.18941  |          0.19744  |                    -0.0080277  |
| all                      | 3h        | XGBoost H                                    |      5 |   155254 |      0.15625  |          0.15617  |                     7.9768e-05 |
| all                      | 3h        | XGBoost H                                    |      6 |    65425 |      0.39086  |          0.37019  |                     0.02067    |
| all                      | 3h        | LSTM 24 h (Phase 1D, seed 0)                 |      1 |   105019 |      0.17743  |          0.17917  |                    -0.0017371  |
| all                      | 3h        | LSTM 24 h (Phase 1D, seed 0)                 |      2 |    35036 |      0.5299   |          0.54641  |                    -0.016515   |
| all                      | 3h        | LSTM 24 h (Phase 1D, seed 0)                 |      3 |    69968 |      0.224    |          0.21954  |                     0.0044622  |
| all                      | 3h        | LSTM 24 h (Phase 1D, seed 0)                 |      4 |    69691 |      0.18941  |          0.18563  |                     0.0037792  |
| all                      | 3h        | LSTM 24 h (Phase 1D, seed 0)                 |      5 |   155254 |      0.15625  |          0.15329  |                     0.002954   |
| all                      | 3h        | LSTM 24 h (Phase 1D, seed 0)                 |      6 |    65425 |      0.39086  |          0.38452  |                     0.0063462  |
| flood_windows_10ft       | 15m       | matched GRU 24 h (Phase 1E, same seed index) |      1 |       80 |      0.46361  |          0.44367  |                     0.019941   |
| flood_windows_10ft       | 15m       | matched GRU 24 h (Phase 1E, same seed index) |      2 |      162 |      0.55889  |          0.57059  |                    -0.011696   |
| flood_windows_10ft       | 15m       | matched GRU 24 h (Phase 1E, same seed index) |      3 |      343 |      0.18349  |          0.19192  |                    -0.0084325  |
| flood_windows_10ft       | 15m       | matched GRU 24 h (Phase 1E, same seed index) |      4 |      432 |      0.13462  |          0.1387   |                    -0.0040839  |
| flood_windows_10ft       | 15m       | matched GRU 24 h (Phase 1E, same seed index) |      5 |      212 |      0.19914  |          0.19192  |                     0.0072249  |
| flood_windows_10ft       | 15m       | matched GRU 24 h (Phase 1E, same seed index) |      6 |      323 |      0.32573  |          0.31557  |                     0.010165   |
| flood_windows_10ft       | 15m       | ridge H                                      |      1 |       80 |      0.46361  |          0.39578  |                     0.067831   |
| flood_windows_10ft       | 15m       | ridge H                                      |      2 |      162 |      0.55889  |          0.42141  |                     0.13748    |
| flood_windows_10ft       | 15m       | ridge H                                      |      3 |      343 |      0.18349  |          0.17997  |                     0.0035136  |
| flood_windows_10ft       | 15m       | ridge H                                      |      4 |      432 |      0.13462  |          0.14585  |                    -0.011235   |
| flood_windows_10ft       | 15m       | ridge H                                      |      5 |      212 |      0.19914  |          0.19844  |                     0.00070556 |
| flood_windows_10ft       | 15m       | ridge H                                      |      6 |      323 |      0.32573  |          0.29235  |                     0.033378   |
| flood_windows_10ft       | 15m       | damped trend                                 |      1 |       80 |      0.46361  |          0.41706  |                     0.046555   |
| flood_windows_10ft       | 15m       | damped trend                                 |      2 |      162 |      0.55889  |          0.45769  |                     0.1012     |
| flood_windows_10ft       | 15m       | damped trend                                 |      3 |      343 |      0.18349  |          0.17691  |                     0.0065746  |
| flood_windows_10ft       | 15m       | damped trend                                 |      4 |      432 |      0.13462  |          0.14968  |                    -0.015065   |
| flood_windows_10ft       | 15m       | damped trend                                 |      5 |      212 |      0.19914  |          0.18667  |                     0.012473   |
| flood_windows_10ft       | 15m       | damped trend                                 |      6 |      323 |      0.32573  |          0.27447  |                     0.051268   |
| flood_windows_10ft       | 15m       | XGBoost H                                    |      1 |       80 |      0.46361  |          0.41054  |                     0.053071   |
| flood_windows_10ft       | 15m       | XGBoost H                                    |      2 |      162 |      0.55889  |          0.53563  |                     0.023262   |
| flood_windows_10ft       | 15m       | XGBoost H                                    |      3 |      343 |      0.18349  |          0.17473  |                     0.0087555  |
| flood_windows_10ft       | 15m       | XGBoost H                                    |      4 |      432 |      0.13462  |          0.13847  |                    -0.0038538  |
| flood_windows_10ft       | 15m       | XGBoost H                                    |      5 |      212 |      0.19914  |          0.19289  |                     0.0062583  |
| flood_windows_10ft       | 15m       | XGBoost H                                    |      6 |      323 |      0.32573  |          0.31813  |                     0.0076049  |
| flood_windows_10ft       | 15m       | LSTM 24 h (Phase 1D, seed 0)                 |      1 |       80 |      0.46361  |          0.48733  |                    -0.023716   |
| flood_windows_10ft       | 15m       | LSTM 24 h (Phase 1D, seed 0)                 |      2 |      162 |      0.55889  |          0.56658  |                    -0.0076862  |
| flood_windows_10ft       | 15m       | LSTM 24 h (Phase 1D, seed 0)                 |      3 |      343 |      0.18349  |          0.16735  |                     0.016138   |
| flood_windows_10ft       | 15m       | LSTM 24 h (Phase 1D, seed 0)                 |      4 |      432 |      0.13462  |          0.13429  |                     0.0003306  |
| flood_windows_10ft       | 15m       | LSTM 24 h (Phase 1D, seed 0)                 |      5 |      212 |      0.19914  |          0.20155  |                    -0.0024037  |
| flood_windows_10ft       | 15m       | LSTM 24 h (Phase 1D, seed 0)                 |      6 |      323 |      0.32573  |          0.32343  |                     0.0023044  |
| flood_windows_10ft       | 30m       | matched GRU 24 h (Phase 1E, same seed index) |      1 |       80 |      0.86525  |          0.82022  |                     0.045029   |
| flood_windows_10ft       | 30m       | matched GRU 24 h (Phase 1E, same seed index) |      2 |      162 |      1.044    |          1.0546   |                    -0.010607   |
| flood_windows_10ft       | 30m       | matched GRU 24 h (Phase 1E, same seed index) |      3 |      343 |      0.35307  |          0.37125  |                    -0.018179   |
| flood_windows_10ft       | 30m       | matched GRU 24 h (Phase 1E, same seed index) |      4 |      432 |      0.27701  |          0.27914  |                    -0.0021278  |
| flood_windows_10ft       | 30m       | matched GRU 24 h (Phase 1E, same seed index) |      5 |      212 |      0.43047  |          0.42267  |                     0.0077981  |
| flood_windows_10ft       | 30m       | matched GRU 24 h (Phase 1E, same seed index) |      6 |      323 |      0.69067  |          0.65588  |                     0.034791   |
| flood_windows_10ft       | 30m       | ridge H                                      |      1 |       80 |      0.86525  |          0.75981  |                     0.10544    |
| flood_windows_10ft       | 30m       | ridge H                                      |      2 |      162 |      1.044    |          0.7563   |                     0.28773    |
| flood_windows_10ft       | 30m       | ridge H                                      |      3 |      343 |      0.35307  |          0.35644  |                    -0.0033783  |
| flood_windows_10ft       | 30m       | ridge H                                      |      4 |      432 |      0.27701  |          0.2973   |                    -0.020289   |
| flood_windows_10ft       | 30m       | ridge H                                      |      5 |      212 |      0.43047  |          0.41967  |                     0.010805   |
| flood_windows_10ft       | 30m       | ridge H                                      |      6 |      323 |      0.69067  |          0.62494  |                     0.065729   |
| flood_windows_10ft       | 30m       | damped trend                                 |      1 |       80 |      0.86525  |          0.85325  |                     0.012007   |
| flood_windows_10ft       | 30m       | damped trend                                 |      2 |      162 |      1.044    |          0.78623  |                     0.25779    |
| flood_windows_10ft       | 30m       | damped trend                                 |      3 |      343 |      0.35307  |          0.35434  |                    -0.001276   |
| flood_windows_10ft       | 30m       | damped trend                                 |      4 |      432 |      0.27701  |          0.28059  |                    -0.0035775  |
| flood_windows_10ft       | 30m       | damped trend                                 |      5 |      212 |      0.43047  |          0.40544  |                     0.025032   |
| flood_windows_10ft       | 30m       | damped trend                                 |      6 |      323 |      0.69067  |          0.59319  |                     0.097481   |
| flood_windows_10ft       | 30m       | XGBoost H                                    |      1 |       80 |      0.86525  |          0.77873  |                     0.086521   |
| flood_windows_10ft       | 30m       | XGBoost H                                    |      2 |      162 |      1.044    |          1.0365   |                     0.0074985  |
| flood_windows_10ft       | 30m       | XGBoost H                                    |      3 |      343 |      0.35307  |          0.34237  |                     0.010691   |
| flood_windows_10ft       | 30m       | XGBoost H                                    |      4 |      432 |      0.27701  |          0.29303  |                    -0.016021   |
| flood_windows_10ft       | 30m       | XGBoost H                                    |      5 |      212 |      0.43047  |          0.42682  |                     0.0036534  |
| flood_windows_10ft       | 30m       | XGBoost H                                    |      6 |      323 |      0.69067  |          0.65404  |                     0.036628   |
| flood_windows_10ft       | 30m       | LSTM 24 h (Phase 1D, seed 0)                 |      1 |       80 |      0.86525  |          0.90048  |                    -0.035229   |
| flood_windows_10ft       | 30m       | LSTM 24 h (Phase 1D, seed 0)                 |      2 |      162 |      1.044    |          1.0814   |                    -0.037385   |
| flood_windows_10ft       | 30m       | LSTM 24 h (Phase 1D, seed 0)                 |      3 |      343 |      0.35307  |          0.32332  |                     0.029749   |
| flood_windows_10ft       | 30m       | LSTM 24 h (Phase 1D, seed 0)                 |      4 |      432 |      0.27701  |          0.27196  |                     0.0050481  |
| flood_windows_10ft       | 30m       | LSTM 24 h (Phase 1D, seed 0)                 |      5 |      212 |      0.43047  |          0.43657  |                    -0.0061006  |
| flood_windows_10ft       | 30m       | LSTM 24 h (Phase 1D, seed 0)                 |      6 |      323 |      0.69067  |          0.64542  |                     0.045254   |
| flood_windows_10ft       | 1h        | matched GRU 24 h (Phase 1E, same seed index) |      1 |       80 |      1.6656   |          1.6105   |                     0.055095   |
| flood_windows_10ft       | 1h        | matched GRU 24 h (Phase 1E, same seed index) |      2 |      162 |      2.1783   |          2.2279   |                    -0.049642   |
| flood_windows_10ft       | 1h        | matched GRU 24 h (Phase 1E, same seed index) |      3 |      343 |      0.78713  |          0.83339  |                    -0.046267   |
| flood_windows_10ft       | 1h        | matched GRU 24 h (Phase 1E, same seed index) |      4 |      432 |      0.57224  |          0.58808  |                    -0.015841   |
| flood_windows_10ft       | 1h        | matched GRU 24 h (Phase 1E, same seed index) |      5 |      212 |      0.96707  |          0.97017  |                    -0.0030973  |
| flood_windows_10ft       | 1h        | matched GRU 24 h (Phase 1E, same seed index) |      6 |      323 |      1.5129   |          1.4007   |                     0.11222    |
| flood_windows_10ft       | 1h        | ridge H                                      |      1 |       80 |      1.6656   |          1.6425   |                     0.02312    |
| flood_windows_10ft       | 1h        | ridge H                                      |      2 |      162 |      2.1783   |          1.7535   |                     0.42479    |
| flood_windows_10ft       | 1h        | ridge H                                      |      3 |      343 |      0.78713  |          0.83484  |                    -0.047716   |
| flood_windows_10ft       | 1h        | ridge H                                      |      4 |      432 |      0.57224  |          0.63495  |                    -0.062709   |
| flood_windows_10ft       | 1h        | ridge H                                      |      5 |      212 |      0.96707  |          0.94587  |                     0.021204   |
| flood_windows_10ft       | 1h        | ridge H                                      |      6 |      323 |      1.5129   |          1.362    |                     0.15089    |
| flood_windows_10ft       | 1h        | damped trend                                 |      1 |       80 |      1.6656   |          1.7345   |                    -0.068867   |
| flood_windows_10ft       | 1h        | damped trend                                 |      2 |      162 |      2.1783   |          1.9026   |                     0.27567    |
| flood_windows_10ft       | 1h        | damped trend                                 |      3 |      343 |      0.78713  |          0.78135  |                     0.0057731  |
| flood_windows_10ft       | 1h        | damped trend                                 |      4 |      432 |      0.57224  |          0.60619  |                    -0.033955   |
| flood_windows_10ft       | 1h        | damped trend                                 |      5 |      212 |      0.96707  |          0.92769  |                     0.039382   |
| flood_windows_10ft       | 1h        | damped trend                                 |      6 |      323 |      1.5129   |          1.4707   |                     0.042185   |
| flood_windows_10ft       | 1h        | XGBoost H                                    |      1 |       80 |      1.6656   |          1.5791   |                     0.086475   |
| flood_windows_10ft       | 1h        | XGBoost H                                    |      2 |      162 |      2.1783   |          2.2128   |                    -0.034525   |
| flood_windows_10ft       | 1h        | XGBoost H                                    |      3 |      343 |      0.78713  |          0.78805  |                    -0.00092186 |
| flood_windows_10ft       | 1h        | XGBoost H                                    |      4 |      432 |      0.57224  |          0.624    |                    -0.051759   |
| flood_windows_10ft       | 1h        | XGBoost H                                    |      5 |      212 |      0.96707  |          0.9218   |                     0.045277   |
| flood_windows_10ft       | 1h        | XGBoost H                                    |      6 |      323 |      1.5129   |          1.4592   |                     0.0537     |
| flood_windows_10ft       | 1h        | LSTM 24 h (Phase 1D, seed 0)                 |      1 |       80 |      1.6656   |          1.7148   |                    -0.049168   |
| flood_windows_10ft       | 1h        | LSTM 24 h (Phase 1D, seed 0)                 |      2 |      162 |      2.1783   |          2.2627   |                    -0.084482   |
| flood_windows_10ft       | 1h        | LSTM 24 h (Phase 1D, seed 0)                 |      3 |      343 |      0.78713  |          0.71728  |                     0.069846   |
| flood_windows_10ft       | 1h        | LSTM 24 h (Phase 1D, seed 0)                 |      4 |      432 |      0.57224  |          0.57663  |                    -0.0043944  |
| flood_windows_10ft       | 1h        | LSTM 24 h (Phase 1D, seed 0)                 |      5 |      212 |      0.96707  |          0.9667   |                     0.00037639 |
| flood_windows_10ft       | 1h        | LSTM 24 h (Phase 1D, seed 0)                 |      6 |      323 |      1.5129   |          1.4118   |                     0.1011     |
| flood_windows_10ft       | 3h        | matched GRU 24 h (Phase 1E, same seed index) |      1 |       80 |      4.3394   |          4.3716   |                    -0.032257   |
| flood_windows_10ft       | 3h        | matched GRU 24 h (Phase 1E, same seed index) |      2 |      162 |      7.0803   |          7.2123   |                    -0.13196    |
| flood_windows_10ft       | 3h        | matched GRU 24 h (Phase 1E, same seed index) |      3 |      343 |      2.8885   |          3.032    |                    -0.14354    |
| flood_windows_10ft       | 3h        | matched GRU 24 h (Phase 1E, same seed index) |      4 |      432 |      2.126    |          2.126    |                    -5.303e-08  |
| flood_windows_10ft       | 3h        | matched GRU 24 h (Phase 1E, same seed index) |      5 |      212 |      3.3536   |          3.3932   |                    -0.039597   |
| flood_windows_10ft       | 3h        | matched GRU 24 h (Phase 1E, same seed index) |      6 |      323 |      5.3077   |          5.0582   |                     0.24945    |
| flood_windows_10ft       | 3h        | ridge H                                      |      1 |       80 |      4.3394   |          4.905    |                    -0.56556    |
| flood_windows_10ft       | 3h        | ridge H                                      |      2 |      162 |      7.0803   |          6.8045   |                     0.27582    |
| flood_windows_10ft       | 3h        | ridge H                                      |      3 |      343 |      2.8885   |          3.0154   |                    -0.1269     |
| flood_windows_10ft       | 3h        | ridge H                                      |      4 |      432 |      2.126    |          2.2088   |                    -0.082868   |
| flood_windows_10ft       | 3h        | ridge H                                      |      5 |      212 |      3.3536   |          3.2455   |                     0.10816    |
| flood_windows_10ft       | 3h        | ridge H                                      |      6 |      323 |      5.3077   |          4.804    |                     0.50366    |
| flood_windows_10ft       | 3h        | damped trend                                 |      1 |       80 |      4.3394   |          4.8042   |                    -0.46483    |
| flood_windows_10ft       | 3h        | damped trend                                 |      2 |      162 |      7.0803   |          6.9469   |                     0.13338    |
| flood_windows_10ft       | 3h        | damped trend                                 |      3 |      343 |      2.8885   |          2.6563   |                     0.23221    |
| flood_windows_10ft       | 3h        | damped trend                                 |      4 |      432 |      2.126    |          2.0779   |                     0.048113   |
| flood_windows_10ft       | 3h        | damped trend                                 |      5 |      212 |      3.3536   |          3.4337   |                    -0.080053   |
| flood_windows_10ft       | 3h        | damped trend                                 |      6 |      323 |      5.3077   |          5.1591   |                     0.14861    |
| flood_windows_10ft       | 3h        | XGBoost H                                    |      1 |       80 |      4.3394   |          4.5642   |                    -0.22485    |
| flood_windows_10ft       | 3h        | XGBoost H                                    |      2 |      162 |      7.0803   |          7.2524   |                    -0.1721     |
| flood_windows_10ft       | 3h        | XGBoost H                                    |      3 |      343 |      2.8885   |          3.1116   |                    -0.22308    |
| flood_windows_10ft       | 3h        | XGBoost H                                    |      4 |      432 |      2.126    |          2.1661   |                    -0.040138   |
| flood_windows_10ft       | 3h        | XGBoost H                                    |      5 |      212 |      3.3536   |          3.3509   |                     0.0027181  |
| flood_windows_10ft       | 3h        | XGBoost H                                    |      6 |      323 |      5.3077   |          4.8948   |                     0.41286    |
| flood_windows_10ft       | 3h        | LSTM 24 h (Phase 1D, seed 0)                 |      1 |       80 |      4.3394   |          4.3786   |                    -0.039161   |
| flood_windows_10ft       | 3h        | LSTM 24 h (Phase 1D, seed 0)                 |      2 |      162 |      7.0803   |          7.37     |                    -0.28973    |
| flood_windows_10ft       | 3h        | LSTM 24 h (Phase 1D, seed 0)                 |      3 |      343 |      2.8885   |          2.8032   |                     0.085271   |
| flood_windows_10ft       | 3h        | LSTM 24 h (Phase 1D, seed 0)                 |      4 |      432 |      2.126    |          2.0689   |                     0.057118   |
| flood_windows_10ft       | 3h        | LSTM 24 h (Phase 1D, seed 0)                 |      5 |      212 |      3.3536   |          3.3124   |                     0.041279   |
| flood_windows_10ft       | 3h        | LSTM 24 h (Phase 1D, seed 0)                 |      6 |      323 |      5.3077   |          5.2103   |                     0.097423   |
| flood_windows_rise4      | 15m       | matched GRU 24 h (Phase 1E, same seed index) |      1 |      188 |      0.3864   |          0.37112  |                     0.015277   |
| flood_windows_rise4      | 15m       | matched GRU 24 h (Phase 1E, same seed index) |      2 |      122 |      0.64833  |          0.6613   |                    -0.012969   |
| flood_windows_rise4      | 15m       | matched GRU 24 h (Phase 1E, same seed index) |      3 |      128 |      0.28818  |          0.30125  |                    -0.013077   |
| flood_windows_rise4      | 15m       | matched GRU 24 h (Phase 1E, same seed index) |      4 |      179 |      0.19137  |          0.19818  |                    -0.0068083  |
| flood_windows_rise4      | 15m       | matched GRU 24 h (Phase 1E, same seed index) |      5 |      139 |      0.26355  |          0.26058  |                     0.0029702  |
| flood_windows_rise4      | 15m       | matched GRU 24 h (Phase 1E, same seed index) |      6 |      278 |      0.348    |          0.33771  |                     0.010286   |
| flood_windows_rise4      | 15m       | ridge H                                      |      1 |      188 |      0.3864   |          0.33357  |                     0.052831   |
| flood_windows_rise4      | 15m       | ridge H                                      |      2 |      122 |      0.64833  |          0.49171  |                     0.15662    |
| flood_windows_rise4      | 15m       | ridge H                                      |      3 |      128 |      0.28818  |          0.28103  |                     0.0071491  |
| flood_windows_rise4      | 15m       | ridge H                                      |      4 |      179 |      0.19137  |          0.2156   |                    -0.024228   |
| flood_windows_rise4      | 15m       | ridge H                                      |      5 |      139 |      0.26355  |          0.29195  |                    -0.028398   |
| flood_windows_rise4      | 15m       | ridge H                                      |      6 |      278 |      0.348    |          0.31189  |                     0.036106   |
| flood_windows_rise4      | 15m       | damped trend                                 |      1 |      188 |      0.3864   |          0.35371  |                     0.032686   |
| flood_windows_rise4      | 15m       | damped trend                                 |      2 |      122 |      0.64833  |          0.53308  |                     0.11525    |
| flood_windows_rise4      | 15m       | damped trend                                 |      3 |      128 |      0.28818  |          0.2759   |                     0.012273   |
| flood_windows_rise4      | 15m       | damped trend                                 |      4 |      179 |      0.19137  |          0.22008  |                    -0.028702   |
| flood_windows_rise4      | 15m       | damped trend                                 |      5 |      139 |      0.26355  |          0.25893  |                     0.0046268  |
| flood_windows_rise4      | 15m       | damped trend                                 |      6 |      278 |      0.348    |          0.28923  |                     0.058771   |
| flood_windows_rise4      | 15m       | XGBoost H                                    |      1 |      188 |      0.3864   |          0.34953  |                     0.036868   |
| flood_windows_rise4      | 15m       | XGBoost H                                    |      2 |      122 |      0.64833  |          0.62899  |                     0.019343   |
| flood_windows_rise4      | 15m       | XGBoost H                                    |      3 |      128 |      0.28818  |          0.27096  |                     0.017214   |
| flood_windows_rise4      | 15m       | XGBoost H                                    |      4 |      179 |      0.19137  |          0.1991   |                    -0.0077212  |
| flood_windows_rise4      | 15m       | XGBoost H                                    |      5 |      139 |      0.26355  |          0.24938  |                     0.014171   |
| flood_windows_rise4      | 15m       | XGBoost H                                    |      6 |      278 |      0.348    |          0.33941  |                     0.0085859  |
| flood_windows_rise4      | 15m       | LSTM 24 h (Phase 1D, seed 0)                 |      1 |      188 |      0.3864   |          0.41486  |                    -0.028455   |
| flood_windows_rise4      | 15m       | LSTM 24 h (Phase 1D, seed 0)                 |      2 |      122 |      0.64833  |          0.65924  |                    -0.010911   |
| flood_windows_rise4      | 15m       | LSTM 24 h (Phase 1D, seed 0)                 |      3 |      128 |      0.28818  |          0.25735  |                     0.030829   |
| flood_windows_rise4      | 15m       | LSTM 24 h (Phase 1D, seed 0)                 |      4 |      179 |      0.19137  |          0.19382  |                    -0.0024449  |
| flood_windows_rise4      | 15m       | LSTM 24 h (Phase 1D, seed 0)                 |      5 |      139 |      0.26355  |          0.27713  |                    -0.013578   |
| flood_windows_rise4      | 15m       | LSTM 24 h (Phase 1D, seed 0)                 |      6 |      278 |      0.348    |          0.34328  |                     0.0047141  |
| flood_windows_rise4      | 30m       | matched GRU 24 h (Phase 1E, same seed index) |      1 |      188 |      0.74387  |          0.71322  |                     0.030646   |
| flood_windows_rise4      | 30m       | matched GRU 24 h (Phase 1E, same seed index) |      2 |      122 |      1.2098   |          1.2213   |                    -0.011569   |
| flood_windows_rise4      | 30m       | matched GRU 24 h (Phase 1E, same seed index) |      3 |      128 |      0.5639   |          0.59292  |                    -0.02902    |
| flood_windows_rise4      | 30m       | matched GRU 24 h (Phase 1E, same seed index) |      4 |      179 |      0.40769  |          0.40845  |                    -0.00075888 |
| flood_windows_rise4      | 30m       | matched GRU 24 h (Phase 1E, same seed index) |      5 |      139 |      0.58523  |          0.58621  |                    -0.00098544 |
| flood_windows_rise4      | 30m       | matched GRU 24 h (Phase 1E, same seed index) |      6 |      278 |      0.74697  |          0.71047  |                     0.036491   |
| flood_windows_rise4      | 30m       | ridge H                                      |      1 |      188 |      0.74387  |          0.67188  |                     0.071986   |
| flood_windows_rise4      | 30m       | ridge H                                      |      2 |      122 |      1.2098   |          0.8817   |                     0.32806    |
| flood_windows_rise4      | 30m       | ridge H                                      |      3 |      128 |      0.5639   |          0.56863  |                    -0.0047391  |
| flood_windows_rise4      | 30m       | ridge H                                      |      4 |      179 |      0.40769  |          0.44575  |                    -0.038068   |
| flood_windows_rise4      | 30m       | ridge H                                      |      5 |      139 |      0.58523  |          0.61922  |                    -0.033993   |
| flood_windows_rise4      | 30m       | ridge H                                      |      6 |      278 |      0.74697  |          0.67697  |                     0.069991   |
| flood_windows_rise4      | 30m       | damped trend                                 |      1 |      188 |      0.74387  |          0.78626  |                    -0.042395   |
| flood_windows_rise4      | 30m       | damped trend                                 |      2 |      122 |      1.2098   |          0.91813  |                     0.29163    |
| flood_windows_rise4      | 30m       | damped trend                                 |      3 |      128 |      0.5639   |          0.56441  |                    -0.00051598 |
| flood_windows_rise4      | 30m       | damped trend                                 |      4 |      179 |      0.40769  |          0.41585  |                    -0.008162   |
| flood_windows_rise4      | 30m       | damped trend                                 |      5 |      139 |      0.58523  |          0.57416  |                     0.011068   |
| flood_windows_rise4      | 30m       | damped trend                                 |      6 |      278 |      0.74697  |          0.63799  |                     0.10898    |
| flood_windows_rise4      | 30m       | XGBoost H                                    |      1 |      188 |      0.74387  |          0.70697  |                     0.036904   |
| flood_windows_rise4      | 30m       | XGBoost H                                    |      2 |      122 |      1.2098   |          1.2187   |                    -0.0089112  |
| flood_windows_rise4      | 30m       | XGBoost H                                    |      3 |      128 |      0.5639   |          0.54169  |                     0.022209   |
| flood_windows_rise4      | 30m       | XGBoost H                                    |      4 |      179 |      0.40769  |          0.43184  |                    -0.024151   |
| flood_windows_rise4      | 30m       | XGBoost H                                    |      5 |      139 |      0.58523  |          0.56258  |                     0.022644   |
| flood_windows_rise4      | 30m       | XGBoost H                                    |      6 |      278 |      0.74697  |          0.70691  |                     0.040057   |
| flood_windows_rise4      | 30m       | LSTM 24 h (Phase 1D, seed 0)                 |      1 |      188 |      0.74387  |          0.78455  |                    -0.040685   |
| flood_windows_rise4      | 30m       | LSTM 24 h (Phase 1D, seed 0)                 |      2 |      122 |      1.2098   |          1.2541   |                    -0.044293   |
| flood_windows_rise4      | 30m       | LSTM 24 h (Phase 1D, seed 0)                 |      3 |      128 |      0.5639   |          0.50785  |                     0.056049   |
| flood_windows_rise4      | 30m       | LSTM 24 h (Phase 1D, seed 0)                 |      4 |      179 |      0.40769  |          0.40241  |                     0.0052731  |
| flood_windows_rise4      | 30m       | LSTM 24 h (Phase 1D, seed 0)                 |      5 |      139 |      0.58523  |          0.60209  |                    -0.016868   |
| flood_windows_rise4      | 30m       | LSTM 24 h (Phase 1D, seed 0)                 |      6 |      278 |      0.74697  |          0.69288  |                     0.054088   |
| flood_windows_rise4      | 1h        | matched GRU 24 h (Phase 1E, same seed index) |      1 |      188 |      1.4445   |          1.4035   |                     0.04103    |
| flood_windows_rise4      | 1h        | matched GRU 24 h (Phase 1E, same seed index) |      2 |      122 |      2.5212   |          2.5751   |                    -0.05388    |
| flood_windows_rise4      | 1h        | matched GRU 24 h (Phase 1E, same seed index) |      3 |      128 |      1.2675   |          1.3403   |                    -0.072758   |
| flood_windows_rise4      | 1h        | matched GRU 24 h (Phase 1E, same seed index) |      4 |      179 |      0.86275  |          0.87593  |                    -0.013179   |
| flood_windows_rise4      | 1h        | matched GRU 24 h (Phase 1E, same seed index) |      5 |      139 |      1.3501   |          1.3672   |                    -0.017189   |
| flood_windows_rise4      | 1h        | matched GRU 24 h (Phase 1E, same seed index) |      6 |      278 |      1.6414   |          1.5234   |                     0.11793    |
| flood_windows_rise4      | 1h        | ridge H                                      |      1 |      188 |      1.4445   |          1.454    |                    -0.0094483  |
| flood_windows_rise4      | 1h        | ridge H                                      |      2 |      122 |      2.5212   |          2.036    |                     0.48517    |
| flood_windows_rise4      | 1h        | ridge H                                      |      3 |      128 |      1.2675   |          1.342    |                    -0.07454    |
| flood_windows_rise4      | 1h        | ridge H                                      |      4 |      179 |      0.86275  |          0.95608  |                    -0.093327   |
| flood_windows_rise4      | 1h        | ridge H                                      |      5 |      139 |      1.3501   |          1.4025   |                    -0.052457   |
| flood_windows_rise4      | 1h        | ridge H                                      |      6 |      278 |      1.6414   |          1.4857   |                     0.15569    |
| flood_windows_rise4      | 1h        | damped trend                                 |      1 |      188 |      1.4445   |          1.5916   |                    -0.14709    |
| flood_windows_rise4      | 1h        | damped trend                                 |      2 |      122 |      2.5212   |          2.2354   |                     0.28575    |
| flood_windows_rise4      | 1h        | damped trend                                 |      3 |      128 |      1.2675   |          1.2536   |                     0.013925   |
| flood_windows_rise4      | 1h        | damped trend                                 |      4 |      179 |      0.86275  |          0.90972  |                    -0.046964   |
| flood_windows_rise4      | 1h        | damped trend                                 |      5 |      139 |      1.3501   |          1.3597   |                    -0.0096308  |
| flood_windows_rise4      | 1h        | damped trend                                 |      6 |      278 |      1.6414   |          1.5982   |                     0.043156   |
| flood_windows_rise4      | 1h        | XGBoost H                                    |      1 |      188 |      1.4445   |          1.4499   |                    -0.0053902  |
| flood_windows_rise4      | 1h        | XGBoost H                                    |      2 |      122 |      2.5212   |          2.5915   |                    -0.07036    |
| flood_windows_rise4      | 1h        | XGBoost H                                    |      3 |      128 |      1.2675   |          1.2576   |                     0.0098887  |
| flood_windows_rise4      | 1h        | XGBoost H                                    |      4 |      179 |      0.86275  |          0.93556  |                    -0.072808   |
| flood_windows_rise4      | 1h        | XGBoost H                                    |      5 |      139 |      1.3501   |          1.3177   |                     0.032323   |
| flood_windows_rise4      | 1h        | XGBoost H                                    |      6 |      278 |      1.6414   |          1.5871   |                     0.054234   |
| flood_windows_rise4      | 1h        | LSTM 24 h (Phase 1D, seed 0)                 |      1 |      188 |      1.4445   |          1.5004   |                    -0.055917   |
| flood_windows_rise4      | 1h        | LSTM 24 h (Phase 1D, seed 0)                 |      2 |      122 |      2.5212   |          2.6183   |                    -0.097154   |
| flood_windows_rise4      | 1h        | LSTM 24 h (Phase 1D, seed 0)                 |      3 |      128 |      1.2675   |          1.1344   |                     0.13313    |
| flood_windows_rise4      | 1h        | LSTM 24 h (Phase 1D, seed 0)                 |      4 |      179 |      0.86275  |          0.86453  |                    -0.0017805  |
| flood_windows_rise4      | 1h        | LSTM 24 h (Phase 1D, seed 0)                 |      5 |      139 |      1.3501   |          1.3539   |                    -0.0038595  |
| flood_windows_rise4      | 1h        | LSTM 24 h (Phase 1D, seed 0)                 |      6 |      278 |      1.6414   |          1.5243   |                     0.11709    |
| flood_windows_rise4      | 3h        | matched GRU 24 h (Phase 1E, same seed index) |      1 |      188 |      3.556    |          3.5514   |                     0.0045321  |
| flood_windows_rise4      | 3h        | matched GRU 24 h (Phase 1E, same seed index) |      2 |      122 |      8.1874   |          8.3275   |                    -0.1401     |
| flood_windows_rise4      | 3h        | matched GRU 24 h (Phase 1E, same seed index) |      3 |      128 |      4.6487   |          4.889    |                    -0.24026    |
| flood_windows_rise4      | 3h        | matched GRU 24 h (Phase 1E, same seed index) |      4 |      179 |      3.1953   |          3.1694   |                     0.02589    |
| flood_windows_rise4      | 3h        | matched GRU 24 h (Phase 1E, same seed index) |      5 |      139 |      4.446    |          4.4972   |                    -0.051142   |
| flood_windows_rise4      | 3h        | matched GRU 24 h (Phase 1E, same seed index) |      6 |      278 |      5.7598   |          5.4916   |                     0.26815    |
| flood_windows_rise4      | 3h        | ridge H                                      |      1 |      188 |      3.556    |          4.0286   |                    -0.47261    |
| flood_windows_rise4      | 3h        | ridge H                                      |      2 |      122 |      8.1874   |          7.9089   |                     0.27857    |
| flood_windows_rise4      | 3h        | ridge H                                      |      3 |      128 |      4.6487   |          4.8456   |                    -0.19685    |
| flood_windows_rise4      | 3h        | ridge H                                      |      4 |      179 |      3.1953   |          3.2915   |                    -0.096221   |
| flood_windows_rise4      | 3h        | ridge H                                      |      5 |      139 |      4.446    |          4.431    |                     0.015008   |
| flood_windows_rise4      | 3h        | ridge H                                      |      6 |      278 |      5.7598   |          5.2366   |                     0.52312    |
| flood_windows_rise4      | 3h        | damped trend                                 |      1 |      188 |      3.556    |          4.0127   |                    -0.45672    |
| flood_windows_rise4      | 3h        | damped trend                                 |      2 |      122 |      8.1874   |          8.2161   |                    -0.028653   |
| flood_windows_rise4      | 3h        | damped trend                                 |      3 |      128 |      4.6487   |          4.2359   |                     0.41283    |
| flood_windows_rise4      | 3h        | damped trend                                 |      4 |      179 |      3.1953   |          3.0757   |                     0.11958    |
| flood_windows_rise4      | 3h        | damped trend                                 |      5 |      139 |      4.446    |          4.675    |                    -0.229      |
| flood_windows_rise4      | 3h        | damped trend                                 |      6 |      278 |      5.7598   |          5.5981   |                     0.16165    |
| flood_windows_rise4      | 3h        | XGBoost H                                    |      1 |      188 |      3.556    |          3.9323   |                    -0.37636    |
| flood_windows_rise4      | 3h        | XGBoost H                                    |      2 |      122 |      8.1874   |          8.4856   |                    -0.29818    |
| flood_windows_rise4      | 3h        | XGBoost H                                    |      3 |      128 |      4.6487   |          4.9738   |                    -0.32508    |
| flood_windows_rise4      | 3h        | XGBoost H                                    |      4 |      179 |      3.1953   |          3.2487   |                    -0.053333   |
| flood_windows_rise4      | 3h        | XGBoost H                                    |      5 |      139 |      4.446    |          4.3941   |                     0.051963   |
| flood_windows_rise4      | 3h        | XGBoost H                                    |      6 |      278 |      5.7598   |          5.3194   |                     0.44037    |
| flood_windows_rise4      | 3h        | LSTM 24 h (Phase 1D, seed 0)                 |      1 |      188 |      3.556    |          3.6115   |                    -0.055551   |
| flood_windows_rise4      | 3h        | LSTM 24 h (Phase 1D, seed 0)                 |      2 |      122 |      8.1874   |          8.5295   |                    -0.34209    |
| flood_windows_rise4      | 3h        | LSTM 24 h (Phase 1D, seed 0)                 |      3 |      128 |      4.6487   |          4.4707   |                     0.17801    |
| flood_windows_rise4      | 3h        | LSTM 24 h (Phase 1D, seed 0)                 |      4 |      179 |      3.1953   |          3.0949   |                     0.10045    |
| flood_windows_rise4      | 3h        | LSTM 24 h (Phase 1D, seed 0)                 |      5 |      139 |      4.446    |          4.3796   |                     0.066433   |
| flood_windows_rise4      | 3h        | LSTM 24 h (Phase 1D, seed 0)                 |      6 |      278 |      5.7598   |          5.6506   |                     0.10921    |
| rising_rows_d1h_ge_0.5ft | 15m       | matched GRU 24 h (Phase 1E, same seed index) |      1 |      153 |      0.42953  |          0.40967  |                     0.019863   |
| rising_rows_d1h_ge_0.5ft | 15m       | matched GRU 24 h (Phase 1E, same seed index) |      2 |      140 |      0.61161  |          0.62386  |                    -0.012251   |
| rising_rows_d1h_ge_0.5ft | 15m       | matched GRU 24 h (Phase 1E, same seed index) |      3 |      121 |      0.29474  |          0.30514  |                    -0.010397   |
| rising_rows_d1h_ge_0.5ft | 15m       | matched GRU 24 h (Phase 1E, same seed index) |      4 |      157 |      0.19443  |          0.20049  |                    -0.0060655  |
| rising_rows_d1h_ge_0.5ft | 15m       | matched GRU 24 h (Phase 1E, same seed index) |      5 |      164 |      0.23901  |          0.23529  |                     0.0037223  |
| rising_rows_d1h_ge_0.5ft | 15m       | matched GRU 24 h (Phase 1E, same seed index) |      6 |      212 |      0.38619  |          0.3729   |                     0.013287   |
| rising_rows_d1h_ge_0.5ft | 15m       | ridge H                                      |      1 |      153 |      0.42953  |          0.38033  |                     0.049205   |
| rising_rows_d1h_ge_0.5ft | 15m       | ridge H                                      |      2 |      140 |      0.61161  |          0.46805  |                     0.14355    |
| rising_rows_d1h_ge_0.5ft | 15m       | ridge H                                      |      3 |      121 |      0.29474  |          0.28308  |                     0.011667   |
| rising_rows_d1h_ge_0.5ft | 15m       | ridge H                                      |      4 |      157 |      0.19443  |          0.21203  |                    -0.017598   |
| rising_rows_d1h_ge_0.5ft | 15m       | ridge H                                      |      5 |      164 |      0.23901  |          0.27145  |                    -0.032445   |
| rising_rows_d1h_ge_0.5ft | 15m       | ridge H                                      |      6 |      212 |      0.38619  |          0.34848  |                     0.037709   |
| rising_rows_d1h_ge_0.5ft | 15m       | damped trend                                 |      1 |      153 |      0.42953  |          0.39888  |                     0.030657   |
| rising_rows_d1h_ge_0.5ft | 15m       | damped trend                                 |      2 |      140 |      0.61161  |          0.50405  |                     0.10756    |
| rising_rows_d1h_ge_0.5ft | 15m       | damped trend                                 |      3 |      121 |      0.29474  |          0.28195  |                     0.012795   |
| rising_rows_d1h_ge_0.5ft | 15m       | damped trend                                 |      4 |      157 |      0.19443  |          0.22716  |                    -0.032727   |
| rising_rows_d1h_ge_0.5ft | 15m       | damped trend                                 |      5 |      164 |      0.23901  |          0.22442  |                     0.014587   |
| rising_rows_d1h_ge_0.5ft | 15m       | damped trend                                 |      6 |      212 |      0.38619  |          0.31366  |                     0.072533   |
| rising_rows_d1h_ge_0.5ft | 15m       | XGBoost H                                    |      1 |      153 |      0.42953  |          0.3846   |                     0.044929   |
| rising_rows_d1h_ge_0.5ft | 15m       | XGBoost H                                    |      2 |      140 |      0.61161  |          0.58785  |                     0.023756   |
| rising_rows_d1h_ge_0.5ft | 15m       | XGBoost H                                    |      3 |      121 |      0.29474  |          0.27445  |                     0.020296   |
| rising_rows_d1h_ge_0.5ft | 15m       | XGBoost H                                    |      4 |      157 |      0.19443  |          0.20106  |                    -0.0066365  |
| rising_rows_d1h_ge_0.5ft | 15m       | XGBoost H                                    |      5 |      164 |      0.23901  |          0.23461  |                     0.0044005  |
| rising_rows_d1h_ge_0.5ft | 15m       | XGBoost H                                    |      6 |      212 |      0.38619  |          0.37889  |                     0.0072992  |
| rising_rows_d1h_ge_0.5ft | 15m       | LSTM 24 h (Phase 1D, seed 0)                 |      1 |      153 |      0.42953  |          0.46465  |                    -0.035117   |
| rising_rows_d1h_ge_0.5ft | 15m       | LSTM 24 h (Phase 1D, seed 0)                 |      2 |      140 |      0.61161  |          0.62244  |                    -0.01083    |
| rising_rows_d1h_ge_0.5ft | 15m       | LSTM 24 h (Phase 1D, seed 0)                 |      3 |      121 |      0.29474  |          0.26329  |                     0.031452   |
| rising_rows_d1h_ge_0.5ft | 15m       | LSTM 24 h (Phase 1D, seed 0)                 |      4 |      157 |      0.19443  |          0.18561  |                     0.0088222  |
| rising_rows_d1h_ge_0.5ft | 15m       | LSTM 24 h (Phase 1D, seed 0)                 |      5 |      164 |      0.23901  |          0.24473  |                    -0.0057208  |
| rising_rows_d1h_ge_0.5ft | 15m       | LSTM 24 h (Phase 1D, seed 0)                 |      6 |      212 |      0.38619  |          0.37939  |                     0.0068013  |
| rising_rows_d1h_ge_0.5ft | 30m       | matched GRU 24 h (Phase 1E, same seed index) |      1 |      153 |      0.80123  |          0.76334  |                     0.037883   |
| rising_rows_d1h_ge_0.5ft | 30m       | matched GRU 24 h (Phase 1E, same seed index) |      2 |      140 |      1.1317   |          1.1452   |                    -0.013468   |
| rising_rows_d1h_ge_0.5ft | 30m       | matched GRU 24 h (Phase 1E, same seed index) |      3 |      121 |      0.53658  |          0.55939  |                    -0.022802   |
| rising_rows_d1h_ge_0.5ft | 30m       | matched GRU 24 h (Phase 1E, same seed index) |      4 |      157 |      0.35058  |          0.35141  |                    -0.00083033 |
| rising_rows_d1h_ge_0.5ft | 30m       | matched GRU 24 h (Phase 1E, same seed index) |      5 |      164 |      0.50175  |          0.50238  |                    -0.00062939 |
| rising_rows_d1h_ge_0.5ft | 30m       | matched GRU 24 h (Phase 1E, same seed index) |      6 |      212 |      0.74962  |          0.703    |                     0.04662    |
| rising_rows_d1h_ge_0.5ft | 30m       | ridge H                                      |      1 |      153 |      0.80123  |          0.74236  |                     0.058866   |
| rising_rows_d1h_ge_0.5ft | 30m       | ridge H                                      |      2 |      140 |      1.1317   |          0.8258   |                     0.30592    |
| rising_rows_d1h_ge_0.5ft | 30m       | ridge H                                      |      3 |      121 |      0.53658  |          0.52658  |                     0.010001   |
| rising_rows_d1h_ge_0.5ft | 30m       | ridge H                                      |      4 |      157 |      0.35058  |          0.37714  |                    -0.026556   |
| rising_rows_d1h_ge_0.5ft | 30m       | ridge H                                      |      5 |      164 |      0.50175  |          0.53898  |                    -0.037238   |
| rising_rows_d1h_ge_0.5ft | 30m       | ridge H                                      |      6 |      212 |      0.74962  |          0.66615  |                     0.083466   |
| rising_rows_d1h_ge_0.5ft | 30m       | damped trend                                 |      1 |      153 |      0.80123  |          0.86059  |                    -0.059361   |
| rising_rows_d1h_ge_0.5ft | 30m       | damped trend                                 |      2 |      140 |      1.1317   |          0.86508  |                     0.26665    |
| rising_rows_d1h_ge_0.5ft | 30m       | damped trend                                 |      3 |      121 |      0.53658  |          0.53716  |                    -0.00057203 |
| rising_rows_d1h_ge_0.5ft | 30m       | damped trend                                 |      4 |      157 |      0.35058  |          0.34594  |                     0.0046395  |
| rising_rows_d1h_ge_0.5ft | 30m       | damped trend                                 |      5 |      164 |      0.50175  |          0.47638  |                     0.025367   |
| rising_rows_d1h_ge_0.5ft | 30m       | damped trend                                 |      6 |      212 |      0.74962  |          0.6027   |                     0.14691    |
| rising_rows_d1h_ge_0.5ft | 30m       | XGBoost H                                    |      1 |      153 |      0.80123  |          0.75781  |                     0.043419   |
| rising_rows_d1h_ge_0.5ft | 30m       | XGBoost H                                    |      2 |      140 |      1.1317   |          1.1296   |                     0.0021672  |
| rising_rows_d1h_ge_0.5ft | 30m       | XGBoost H                                    |      3 |      121 |      0.53658  |          0.50265  |                     0.03393    |
| rising_rows_d1h_ge_0.5ft | 30m       | XGBoost H                                    |      4 |      157 |      0.35058  |          0.3759   |                    -0.025321   |
| rising_rows_d1h_ge_0.5ft | 30m       | XGBoost H                                    |      5 |      164 |      0.50175  |          0.49872  |                     0.0030214  |
| rising_rows_d1h_ge_0.5ft | 30m       | XGBoost H                                    |      6 |      212 |      0.74962  |          0.71016  |                     0.039453   |
| rising_rows_d1h_ge_0.5ft | 30m       | LSTM 24 h (Phase 1D, seed 0)                 |      1 |      153 |      0.80123  |          0.84778  |                    -0.046555   |
| rising_rows_d1h_ge_0.5ft | 30m       | LSTM 24 h (Phase 1D, seed 0)                 |      2 |      140 |      1.1317   |          1.1718   |                    -0.040105   |
| rising_rows_d1h_ge_0.5ft | 30m       | LSTM 24 h (Phase 1D, seed 0)                 |      3 |      121 |      0.53658  |          0.47601  |                     0.060572   |
| rising_rows_d1h_ge_0.5ft | 30m       | LSTM 24 h (Phase 1D, seed 0)                 |      4 |      157 |      0.35058  |          0.31573  |                     0.034852   |
| rising_rows_d1h_ge_0.5ft | 30m       | LSTM 24 h (Phase 1D, seed 0)                 |      5 |      164 |      0.50175  |          0.50329  |                    -0.0015426  |
| rising_rows_d1h_ge_0.5ft | 30m       | LSTM 24 h (Phase 1D, seed 0)                 |      6 |      212 |      0.74962  |          0.67528  |                     0.074336   |
| rising_rows_d1h_ge_0.5ft | 1h        | matched GRU 24 h (Phase 1E, same seed index) |      1 |      153 |      1.4802   |          1.4446   |                     0.035652   |
| rising_rows_d1h_ge_0.5ft | 1h        | matched GRU 24 h (Phase 1E, same seed index) |      2 |      140 |      2.3241   |          2.3808   |                    -0.05669    |
| rising_rows_d1h_ge_0.5ft | 1h        | matched GRU 24 h (Phase 1E, same seed index) |      3 |      121 |      1.0753   |          1.1392   |                    -0.063972   |
| rising_rows_d1h_ge_0.5ft | 1h        | matched GRU 24 h (Phase 1E, same seed index) |      4 |      157 |      0.66198  |          0.6907   |                    -0.028713   |
| rising_rows_d1h_ge_0.5ft | 1h        | matched GRU 24 h (Phase 1E, same seed index) |      5 |      164 |      1.0592   |          1.088    |                    -0.028771   |
| rising_rows_d1h_ge_0.5ft | 1h        | matched GRU 24 h (Phase 1E, same seed index) |      6 |      212 |      1.4397   |          1.2665   |                     0.17319    |
| rising_rows_d1h_ge_0.5ft | 1h        | ridge H                                      |      1 |      153 |      1.4802   |          1.557    |                    -0.076751   |
| rising_rows_d1h_ge_0.5ft | 1h        | ridge H                                      |      2 |      140 |      2.3241   |          1.8528   |                     0.47133    |
| rising_rows_d1h_ge_0.5ft | 1h        | ridge H                                      |      3 |      121 |      1.0753   |          1.1143   |                    -0.03908    |
| rising_rows_d1h_ge_0.5ft | 1h        | ridge H                                      |      4 |      157 |      0.66198  |          0.74946  |                    -0.087479   |
| rising_rows_d1h_ge_0.5ft | 1h        | ridge H                                      |      5 |      164 |      1.0592   |          1.1281   |                    -0.068916   |
| rising_rows_d1h_ge_0.5ft | 1h        | ridge H                                      |      6 |      212 |      1.4397   |          1.213    |                     0.22665    |
| rising_rows_d1h_ge_0.5ft | 1h        | damped trend                                 |      1 |      153 |      1.4802   |          1.6771   |                    -0.19685    |
| rising_rows_d1h_ge_0.5ft | 1h        | damped trend                                 |      2 |      140 |      2.3241   |          2.0155   |                     0.30862    |
| rising_rows_d1h_ge_0.5ft | 1h        | damped trend                                 |      3 |      121 |      1.0753   |          1.0239   |                     0.051389   |
| rising_rows_d1h_ge_0.5ft | 1h        | damped trend                                 |      4 |      157 |      0.66198  |          0.72932  |                    -0.06734    |
| rising_rows_d1h_ge_0.5ft | 1h        | damped trend                                 |      5 |      164 |      1.0592   |          1.0954   |                    -0.036166   |
| rising_rows_d1h_ge_0.5ft | 1h        | damped trend                                 |      6 |      212 |      1.4397   |          1.3335   |                     0.1062     |
| rising_rows_d1h_ge_0.5ft | 1h        | XGBoost H                                    |      1 |      153 |      1.4802   |          1.5087   |                    -0.028501   |
| rising_rows_d1h_ge_0.5ft | 1h        | XGBoost H                                    |      2 |      140 |      2.3241   |          2.3912   |                    -0.067152   |
| rising_rows_d1h_ge_0.5ft | 1h        | XGBoost H                                    |      3 |      121 |      1.0753   |          1.0613   |                     0.013997   |
| rising_rows_d1h_ge_0.5ft | 1h        | XGBoost H                                    |      4 |      157 |      0.66198  |          0.76062  |                    -0.098634   |
| rising_rows_d1h_ge_0.5ft | 1h        | XGBoost H                                    |      5 |      164 |      1.0592   |          1.0369   |                     0.022284   |
| rising_rows_d1h_ge_0.5ft | 1h        | XGBoost H                                    |      6 |      212 |      1.4397   |          1.3837   |                     0.056013   |
| rising_rows_d1h_ge_0.5ft | 1h        | LSTM 24 h (Phase 1D, seed 0)                 |      1 |      153 |      1.4802   |          1.5375   |                    -0.057281   |
| rising_rows_d1h_ge_0.5ft | 1h        | LSTM 24 h (Phase 1D, seed 0)                 |      2 |      140 |      2.3241   |          2.4146   |                    -0.090538   |
| rising_rows_d1h_ge_0.5ft | 1h        | LSTM 24 h (Phase 1D, seed 0)                 |      3 |      121 |      1.0753   |          0.92035  |                     0.15492    |
| rising_rows_d1h_ge_0.5ft | 1h        | LSTM 24 h (Phase 1D, seed 0)                 |      4 |      157 |      0.66198  |          0.62604  |                     0.035941   |
| rising_rows_d1h_ge_0.5ft | 1h        | LSTM 24 h (Phase 1D, seed 0)                 |      5 |      164 |      1.0592   |          1.0586   |                     0.00062065 |
| rising_rows_d1h_ge_0.5ft | 1h        | LSTM 24 h (Phase 1D, seed 0)                 |      6 |      212 |      1.4397   |          1.2578   |                     0.18183    |
| rising_rows_d1h_ge_0.5ft | 3h        | matched GRU 24 h (Phase 1E, same seed index) |      1 |      153 |      2.8274   |          2.8853   |                    -0.057935   |
| rising_rows_d1h_ge_0.5ft | 3h        | matched GRU 24 h (Phase 1E, same seed index) |      2 |      140 |      6.5389   |          6.7023   |                    -0.16341    |
| rising_rows_d1h_ge_0.5ft | 3h        | matched GRU 24 h (Phase 1E, same seed index) |      3 |      121 |      3.3199   |          3.5746   |                    -0.25469    |
| rising_rows_d1h_ge_0.5ft | 3h        | matched GRU 24 h (Phase 1E, same seed index) |      4 |      157 |      2.5069   |          2.5189   |                    -0.012025   |
| rising_rows_d1h_ge_0.5ft | 3h        | matched GRU 24 h (Phase 1E, same seed index) |      5 |      164 |      3.0483   |          3.1076   |                    -0.05925    |
| rising_rows_d1h_ge_0.5ft | 3h        | matched GRU 24 h (Phase 1E, same seed index) |      6 |      212 |      4.6143   |          4.1742   |                     0.4401     |
| rising_rows_d1h_ge_0.5ft | 3h        | ridge H                                      |      1 |      153 |      2.8274   |          3.7494   |                    -0.92203    |
| rising_rows_d1h_ge_0.5ft | 3h        | ridge H                                      |      2 |      140 |      6.5389   |          6.0889   |                     0.45004    |
| rising_rows_d1h_ge_0.5ft | 3h        | ridge H                                      |      3 |      121 |      3.3199   |          3.4607   |                    -0.14079    |
| rising_rows_d1h_ge_0.5ft | 3h        | ridge H                                      |      4 |      157 |      2.5069   |          2.5589   |                    -0.052025   |
| rising_rows_d1h_ge_0.5ft | 3h        | ridge H                                      |      5 |      164 |      3.0483   |          3.0659   |                    -0.017595   |
| rising_rows_d1h_ge_0.5ft | 3h        | ridge H                                      |      6 |      212 |      4.6143   |          3.6887   |                     0.92558    |
| rising_rows_d1h_ge_0.5ft | 3h        | damped trend                                 |      1 |      153 |      2.8274   |          3.4709   |                    -0.64355    |
| rising_rows_d1h_ge_0.5ft | 3h        | damped trend                                 |      2 |      140 |      6.5389   |          6.3148   |                     0.22409    |
| rising_rows_d1h_ge_0.5ft | 3h        | damped trend                                 |      3 |      121 |      3.3199   |          2.5882   |                     0.73171    |
| rising_rows_d1h_ge_0.5ft | 3h        | damped trend                                 |      4 |      157 |      2.5069   |          2.471    |                     0.035819   |
| rising_rows_d1h_ge_0.5ft | 3h        | damped trend                                 |      5 |      164 |      3.0483   |          3.4413   |                    -0.39294    |
| rising_rows_d1h_ge_0.5ft | 3h        | damped trend                                 |      6 |      212 |      4.6143   |          4.1508   |                     0.46349    |
| rising_rows_d1h_ge_0.5ft | 3h        | XGBoost H                                    |      1 |      153 |      2.8274   |          3.5278   |                    -0.70037    |
| rising_rows_d1h_ge_0.5ft | 3h        | XGBoost H                                    |      2 |      140 |      6.5389   |          6.7281   |                    -0.18915    |
| rising_rows_d1h_ge_0.5ft | 3h        | XGBoost H                                    |      3 |      121 |      3.3199   |          3.6638   |                    -0.34391    |
| rising_rows_d1h_ge_0.5ft | 3h        | XGBoost H                                    |      4 |      157 |      2.5069   |          2.5645   |                    -0.057619   |
| rising_rows_d1h_ge_0.5ft | 3h        | XGBoost H                                    |      5 |      164 |      3.0483   |          2.9656   |                     0.082759   |
| rising_rows_d1h_ge_0.5ft | 3h        | XGBoost H                                    |      6 |      212 |      4.6143   |          3.8257   |                     0.78857    |
| rising_rows_d1h_ge_0.5ft | 3h        | LSTM 24 h (Phase 1D, seed 0)                 |      1 |      153 |      2.8274   |          2.8471   |                    -0.019685   |
| rising_rows_d1h_ge_0.5ft | 3h        | LSTM 24 h (Phase 1D, seed 0)                 |      2 |      140 |      6.5389   |          6.863    |                    -0.32409    |
| rising_rows_d1h_ge_0.5ft | 3h        | LSTM 24 h (Phase 1D, seed 0)                 |      3 |      121 |      3.3199   |          3.0592   |                     0.26071    |
| rising_rows_d1h_ge_0.5ft | 3h        | LSTM 24 h (Phase 1D, seed 0)                 |      4 |      157 |      2.5069   |          2.3444   |                     0.1625     |
| rising_rows_d1h_ge_0.5ft | 3h        | LSTM 24 h (Phase 1D, seed 0)                 |      5 |      164 |      3.0483   |          2.9317   |                     0.11661    |
| rising_rows_d1h_ge_0.5ft | 3h        | LSTM 24 h (Phase 1D, seed 0)                 |      6 |      212 |      4.6143   |          4.4342   |                     0.18012    |