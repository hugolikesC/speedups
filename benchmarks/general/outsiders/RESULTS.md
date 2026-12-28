# Independent applications for 99 fixed programs

Manifest SHA-256 e3796385c47f9edb9e3fcbf6de60f4be70471d7ebf47a75103fa56136d1ed8d3. Seeds 4771048 and 4614655. Each method starts from fresh inputs, builds any indexes, returns a complete answer and releases its working state. One warmup is excluded from the ten scored calls. No implementation was chosen using these results.

- CPython 3.13.18 on Darwin arm64, 1 batch records
- CPython 3.15.3 on Darwin arm64, 1 batch records

Ordinary traffic is primary. Each ratio divides a control median by the optimized median. Above one favors optimized. Fastest is the best correct alternative available on each job. All four restricts it to jobs with all four alternatives. Special is the application specialist. Base takes the faster of Direct and Strong and requires both. Rival is the independent challenger. Fastest and Base have hindsight. A tied label uses Direct, Strong, Rival, Special order.

GM gives each eligible job equal weight. Both counts targets with two wins among targets with two eligible jobs. Wins and losses are strict and use unrounded times. Dashes mark unavailable measurements or ratios. A failed reference blocks ratios for that job. See the inventory for every issue. These synthetic workloads do not establish general odds of improvement.

## Ordinary traffic

Each runtime has 198 planned jobs. N counts comparable jobs for that row. Totals sum job medians in milliseconds over exactly those jobs.

| Python | Control | N | Control ms | Opt ms | GM | Min | Max | Wins | Ties | Losses | Both |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3.13 | Fastest | 198 | 14.0982 | 34.9484 | 0.40723 | 0.07818 | 2.05343 | 12 | 0 | 186 | 5/99 |
| 3.13 | All four | 198 | 14.0982 | 34.9484 | 0.40723 | 0.07818 | 2.05343 | 12 | 0 | 186 | 5/99 |
| 3.13 | Special | 198 | 16.0535 | 34.9484 | 0.44680 | 0.07818 | 3.04846 | 23 | 0 | 175 | 10/99 |
| 3.13 | Base | 198 | 37.6465 | 34.9484 | 1.19170 | 0.18111 | 10.45531 | 109 | 0 | 89 | 52/99 |
| 3.13 | Rival | 198 | 27.7323 | 34.9484 | 0.69768 | 0.08516 | 5.27599 | 41 | 0 | 157 | 18/99 |
| 3.15 | Fastest | 198 | 12.7739 | 31.8141 | 0.40385 | 0.06603 | 1.97254 | 8 | 0 | 190 | 3/99 |
| 3.15 | All four | 198 | 12.7739 | 31.8141 | 0.40385 | 0.06603 | 1.97254 | 8 | 0 | 190 | 3/99 |
| 3.15 | Special | 198 | 14.6769 | 31.8141 | 0.44121 | 0.06603 | 3.11535 | 19 | 0 | 179 | 8/99 |
| 3.15 | Base | 198 | 32.8624 | 31.8141 | 1.15102 | 0.17874 | 10.81315 | 114 | 0 | 84 | 53/99 |
| 3.15 | Rival | 198 | 23.9466 | 31.8141 | 0.67686 | 0.12001 | 4.64473 | 38 | 0 | 160 | 15/99 |

### 3.13 · ordinary · microseconds per job

| Job | Direct | Strong | Opt | Rival | Special | Fastest label | Fastest/Opt | Special/Opt | Base/Opt | Faster methods |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A/ordinary/4771048 | 100.6880 | 49.6040 | 52.0835 | 44.4165 | 82.7080 | competitor | 0.85279 | 1.58799 | 0.95239 | strong, competitor |
| A/ordinary/4614655 | 98.4165 | 43.8545 | 45.2915 | 37.4170 | 70.8335 | competitor | 0.82614 | 1.56395 | 0.96827 | strong, competitor |
| B/ordinary/4771048 | 408.7920 | 364.8960 | 174.7710 | 153.2085 | 90.8125 | special | 0.51961 | 0.51961 | 2.08785 | competitor, special |
| B/ordinary/4614655 | 373.8545 | 342.5000 | 161.2500 | 149.6875 | 90.5625 | special | 0.56163 | 0.56163 | 2.12403 | competitor, special |
| C/ordinary/4771048 | 114.1460 | 35.1875 | 42.3335 | 14.5830 | 14.6250 | competitor | 0.34448 | 0.34547 | 0.83120 | strong, competitor, special |
| C/ordinary/4614655 | 142.2290 | 27.4375 | 45.5210 | 16.9375 | 15.3960 | special | 0.33822 | 0.33822 | 0.60274 | strong, competitor, special |
| D/ordinary/4771048 | 71.7500 | 124.3960 | 104.5210 | 84.1670 | 29.3750 | special | 0.28104 | 0.28104 | 0.68646 | direct, competitor, special |
| D/ordinary/4614655 | 69.8125 | 92.8540 | 97.5415 | 76.6660 | 25.6665 | special | 0.26313 | 0.26313 | 0.71572 | direct, strong, competitor, special |
| E/ordinary/4771048 | 118.9995 | 77.8330 | 100.9790 | 56.0205 | 42.0000 | special | 0.41593 | 0.41593 | 0.77078 | strong, competitor, special |
| E/ordinary/4614655 | 114.8130 | 72.9170 | 105.3125 | 54.5210 | 39.9790 | special | 0.37962 | 0.37962 | 0.69239 | strong, competitor, special |
| F/ordinary/4771048 | 271.5005 | 83.1870 | 110.2505 | 84.6455 | 142.4790 | strong | 0.75453 | 1.29232 | 0.75453 | strong, competitor |
| F/ordinary/4614655 | 261.7920 | 91.3750 | 112.5835 | 83.6665 | 84.9790 | competitor | 0.74315 | 0.75481 | 0.81162 | strong, competitor, special |
| G/ordinary/4771048 | 243.6875 | 71.0840 | 71.1870 | 350.0415 | 66.6670 | special | 0.93651 | 0.93651 | 0.99855 | strong, special |
| G/ordinary/4614655 | 230.1040 | 61.2085 | 64.1665 | 338.5415 | 57.2705 | special | 0.89253 | 0.89253 | 0.95390 | strong, special |
| H/ordinary/4771048 | 834.0000 | 311.5005 | 188.5205 | 66.4585 | 113.6875 | competitor | 0.35253 | 0.60305 | 1.65234 | competitor, special |
| H/ordinary/4614655 | 772.1250 | 283.3960 | 168.8330 | 194.2080 | 101.0005 | special | 0.59823 | 0.59823 | 1.67856 | special |
| I/ordinary/4771048 | 142.2085 | 25.8540 | 19.7500 | 22.6250 | 34.8540 | competitor | 1.14557 | 1.76476 | 1.30906 | none |
| I/ordinary/4614655 | 107.9995 | 26.9165 | 19.5630 | 20.4165 | 34.6250 | competitor | 1.04363 | 1.76992 | 1.37589 | none |
| J/ordinary/4771048 | 429.0205 | 231.1670 | 154.6460 | 230.1040 | 76.0835 | special | 0.49198 | 0.49198 | 1.49481 | special |
| J/ordinary/4614655 | 422.0830 | 218.7085 | 124.6045 | 183.8335 | 66.5210 | special | 0.53386 | 0.53386 | 1.75522 | special |
| K/ordinary/4771048 | 1065.6665 | 551.0625 | 560.5205 | 1047.0415 | 307.1245 | special | 0.54793 | 0.54793 | 0.98313 | strong, special |
| K/ordinary/4614655 | 1038.9375 | 544.5420 | 549.1040 | 1030.7500 | 268.2290 | special | 0.48848 | 0.48848 | 0.99169 | strong, special |
| L/ordinary/4771048 | 192.3745 | 70.5410 | 31.3965 | 23.7295 | 22.3125 | special | 0.71067 | 0.71067 | 2.24678 | competitor, special |
| L/ordinary/4614655 | 198.8125 | 72.2500 | 34.2915 | 23.6665 | 22.3955 | special | 0.65309 | 0.65309 | 2.10694 | competitor, special |
| M/ordinary/4771048 | 402.7495 | 235.2285 | 23.0835 | 21.2915 | 8.6455 | special | 0.37453 | 0.37453 | 10.19033 | competitor, special |
| M/ordinary/4614655 | 405.2085 | 236.7710 | 22.6460 | 20.3955 | 6.7500 | special | 0.29807 | 0.29807 | 10.45531 | competitor, special |
| N/ordinary/4771048 | 454.8125 | 17.7290 | 18.3330 | 11.0000 | 5.9375 | special | 0.32387 | 0.32387 | 0.96705 | strong, competitor, special |
| N/ordinary/4614655 | 468.3335 | 19.0415 | 21.6455 | 13.6670 | 6.5835 | special | 0.30415 | 0.30415 | 0.87970 | strong, competitor, special |
| O/ordinary/4771048 | 105.8335 | 90.7085 | 55.7710 | 12.0835 | 12.5830 | competitor | 0.21666 | 0.22562 | 1.62645 | competitor, special |
| O/ordinary/4614655 | 112.2915 | 91.2500 | 56.3335 | 12.0625 | 12.6250 | competitor | 0.21413 | 0.22411 | 1.61982 | competitor, special |
| P/ordinary/4771048 | 301.2505 | 150.2920 | 199.2920 | 44.3335 | 56.7500 | competitor | 0.22245 | 0.28476 | 0.75413 | strong, competitor, special |
| P/ordinary/4614655 | 293.7915 | 150.1040 | 184.4580 | 43.0835 | 49.5830 | competitor | 0.23357 | 0.26880 | 0.81376 | strong, competitor, special |
| Q/ordinary/4771048 | 63.6455 | 85.0000 | 64.8545 | 62.5625 | 85.3750 | competitor | 0.96466 | 1.31641 | 0.98136 | direct, competitor |
| Q/ordinary/4614655 | 68.6665 | 92.0210 | 75.2920 | 69.0415 | 91.9165 | direct | 0.91200 | 1.22080 | 0.91200 | direct, competitor |
| R/ordinary/4771048 | 290.8750 | 61.0000 | 51.2080 | 28.0420 | 32.5835 | competitor | 0.54761 | 0.63630 | 1.19122 | competitor, special |
| R/ordinary/4614655 | 205.7290 | 49.4165 | 44.2290 | 20.8955 | 24.6035 | competitor | 0.47244 | 0.55628 | 1.11729 | competitor, special |
| S/ordinary/4771048 | 484.2500 | 145.0210 | 568.2085 | 195.8545 | 291.5205 | strong | 0.25522 | 0.51305 | 0.25522 | direct, strong, competitor, special |
| S/ordinary/4614655 | 541.1250 | 268.7085 | 592.3750 | 303.5000 | 358.3540 | strong | 0.45361 | 0.60494 | 0.45361 | direct, strong, competitor, special |
| T/ordinary/4771048 | 1301.0835 | 547.0625 | 397.9370 | 341.2085 | 148.8335 | special | 0.37401 | 0.37401 | 1.37475 | competitor, special |
| T/ordinary/4614655 | 961.0210 | 364.9585 | 355.2710 | 296.0625 | 113.5835 | special | 0.31971 | 0.31971 | 1.02727 | competitor, special |
| U/ordinary/4771048 | 616.1455 | 286.1665 | 379.7710 | 153.9790 | 150.7495 | special | 0.39695 | 0.39695 | 0.75352 | strong, competitor, special |
| U/ordinary/4614655 | 663.3130 | 207.1460 | 308.3335 | 140.4795 | 138.2715 | special | 0.44845 | 0.44845 | 0.67182 | strong, competitor, special |
| V/ordinary/4771048 | 498.2915 | 424.4585 | 505.3545 | 44.5000 | 45.5835 | competitor | 0.08806 | 0.09020 | 0.83992 | direct, strong, competitor, special |
| V/ordinary/4614655 | 492.0415 | 501.6040 | 515.4585 | 43.8955 | 44.1875 | competitor | 0.08516 | 0.08572 | 0.95457 | direct, strong, competitor, special |
| W/ordinary/4771048 | 352.1875 | 190.8965 | 255.6250 | 146.9790 | 174.5000 | competitor | 0.57498 | 0.68264 | 0.74678 | strong, competitor, special |
| W/ordinary/4614655 | 365.7710 | 208.1875 | 276.2915 | 151.6460 | 184.6665 | competitor | 0.54886 | 0.66838 | 0.75351 | strong, competitor, special |
| X/ordinary/4771048 | 221.6875 | 116.3540 | 144.5625 | 192.3745 | 37.8955 | special | 0.26214 | 0.26214 | 0.80487 | strong, special |
| X/ordinary/4614655 | 224.6665 | 109.4585 | 142.5625 | 185.8955 | 40.1880 | special | 0.28190 | 0.28190 | 0.76779 | strong, special |
| Y/ordinary/4771048 | 897.9995 | 253.8330 | 149.3125 | 160.6460 | 215.5415 | competitor | 1.07590 | 1.44356 | 1.70001 | none |
| Y/ordinary/4614655 | 871.9795 | 259.7705 | 150.5205 | 151.2500 | 217.5835 | competitor | 1.00485 | 1.44554 | 1.72581 | none |
| Z/ordinary/4771048 | 986.9375 | 553.7085 | 232.7500 | 106.2505 | 143.7920 | competitor | 0.45650 | 0.61780 | 2.37898 | competitor, special |
| Z/ordinary/4614655 | 1102.6455 | 554.6670 | 234.8745 | 113.0835 | 154.1670 | competitor | 0.48146 | 0.65638 | 2.36155 | competitor, special |
| AA/ordinary/4771048 | 239.2085 | 101.2915 | 252.0835 | 74.4580 | 19.7080 | special | 0.07818 | 0.07818 | 0.40182 | direct, strong, competitor, special |
| AA/ordinary/4614655 | 280.3335 | 62.0000 | 29.0205 | 78.5620 | 21.6250 | special | 0.74516 | 0.74516 | 2.13642 | special |
| AB/ordinary/4771048 | 331.7915 | 119.2500 | 206.1460 | 113.4795 | 95.5830 | special | 0.46367 | 0.46367 | 0.57847 | strong, competitor, special |
| AB/ordinary/4614655 | 345.0415 | 124.8540 | 215.5830 | 127.1045 | 94.9375 | special | 0.44038 | 0.44038 | 0.57915 | strong, competitor, special |
| AC/ordinary/4771048 | 81.8540 | 86.8125 | 98.8125 | 91.3125 | 47.3750 | special | 0.47944 | 0.47944 | 0.82838 | direct, strong, competitor, special |
| AC/ordinary/4614655 | 75.3125 | 79.6460 | 91.5420 | 90.5835 | 43.5205 | special | 0.47542 | 0.47542 | 0.82271 | direct, strong, competitor, special |
| AD/ordinary/4771048 | 351.2710 | 170.9580 | 30.3750 | 18.0000 | 15.8750 | special | 0.52263 | 0.52263 | 5.62825 | competitor, special |
| AD/ordinary/4614655 | 403.4795 | 158.0420 | 27.0205 | 16.6250 | 15.2295 | special | 0.56363 | 0.56363 | 5.84897 | competitor, special |
| AE/ordinary/4771048 | 77.3120 | 82.4585 | 127.0835 | 104.3540 | 26.5830 | special | 0.20918 | 0.20918 | 0.60836 | direct, strong, competitor, special |
| AE/ordinary/4614655 | 82.7705 | 99.6875 | 121.4370 | 99.1465 | 24.5840 | special | 0.20244 | 0.20244 | 0.68159 | direct, strong, competitor, special |
| AF/ordinary/4771048 | 210.8125 | 136.3335 | 109.2495 | 105.0835 | 47.5410 | special | 0.43516 | 0.43516 | 1.24791 | competitor, special |
| AF/ordinary/4614655 | 203.4375 | 125.9790 | 121.8750 | 127.8540 | 46.1250 | special | 0.37846 | 0.37846 | 1.03367 | special |
| AG/ordinary/4771048 | 571.0625 | 273.9375 | 263.5210 | 176.1880 | 153.9585 | special | 0.58424 | 0.58424 | 1.03953 | competitor, special |
| AG/ordinary/4614655 | 555.9370 | 235.5625 | 217.8540 | 135.0205 | 116.3540 | special | 0.53409 | 0.53409 | 1.08129 | competitor, special |
| AH/ordinary/4771048 | 1032.4170 | 209.9580 | 193.5625 | 51.6045 | 160.9380 | competitor | 0.26660 | 0.83145 | 1.08470 | competitor, special |
| AH/ordinary/4614655 | 1073.2085 | 212.5625 | 172.9795 | 47.5830 | 154.4580 | competitor | 0.27508 | 0.89293 | 1.22883 | competitor, special |
| AI/ordinary/4771048 | 276.3545 | 239.8540 | 298.8335 | 378.7085 | 33.6040 | special | 0.11245 | 0.11245 | 0.80263 | direct, strong, special |
| AI/ordinary/4614655 | 281.2920 | 242.2500 | 281.5215 | 387.4375 | 33.5625 | special | 0.11922 | 0.11922 | 0.86050 | direct, strong, special |
| AJ/ordinary/4771048 | 316.9375 | 358.7295 | 348.5630 | 280.0415 | 55.2920 | special | 0.15863 | 0.15863 | 0.90927 | direct, competitor, special |
| AJ/ordinary/4614655 | 298.8125 | 348.2710 | 334.9585 | 262.7920 | 42.7705 | special | 0.12769 | 0.12769 | 0.89209 | direct, competitor, special |
| AK/ordinary/4771048 | 381.7920 | 298.5420 | 150.0415 | 315.6250 | 113.2080 | special | 0.75451 | 0.75451 | 1.98973 | special |
| AK/ordinary/4614655 | 375.9795 | 306.3335 | 156.3745 | 294.6245 | 98.4375 | special | 0.62950 | 0.62950 | 1.95897 | special |
| AL/ordinary/4771048 | 720.5210 | 123.4790 | 33.6460 | 23.4370 | 18.4165 | special | 0.54736 | 0.54736 | 3.66995 | competitor, special |
| AL/ordinary/4614655 | 664.4370 | 106.0625 | 29.6665 | 18.5205 | 16.8540 | special | 0.56812 | 0.56812 | 3.57516 | competitor, special |
| AM/ordinary/4771048 | 167.5000 | 133.0830 | 217.1665 | 60.7495 | 33.6875 | special | 0.15512 | 0.15512 | 0.61282 | direct, strong, competitor, special |
| AM/ordinary/4614655 | 154.3955 | 125.8125 | 183.6665 | 56.8750 | 26.4790 | special | 0.14417 | 0.14417 | 0.68501 | direct, strong, competitor, special |
| AN/ordinary/4771048 | 175.1665 | 173.0210 | 173.2500 | 112.3125 | 69.8335 | special | 0.40308 | 0.40308 | 0.99868 | strong, competitor, special |
| AN/ordinary/4614655 | 170.7085 | 169.7710 | 182.9790 | 116.4585 | 74.0210 | special | 0.40453 | 0.40453 | 0.92782 | direct, strong, competitor, special |
| AO/ordinary/4771048 | 287.1250 | 68.6460 | 32.6875 | 9.7920 | 9.6660 | special | 0.29571 | 0.29571 | 2.10007 | competitor, special |
| AO/ordinary/4614655 | 298.2915 | 70.3755 | 33.0625 | 10.0625 | 9.9790 | special | 0.30182 | 0.30182 | 2.12856 | competitor, special |
| AP/ordinary/4771048 | 436.3125 | 370.1665 | 452.3335 | 271.9370 | 43.3335 | special | 0.09580 | 0.09580 | 0.81835 | direct, strong, competitor, special |
| AP/ordinary/4614655 | 365.8750 | 317.0205 | 377.0000 | 242.5000 | 44.1665 | special | 0.11715 | 0.11715 | 0.84090 | direct, strong, competitor, special |
| AQ/ordinary/4771048 | 331.5625 | 88.7920 | 350.7915 | 120.2290 | 40.0410 | special | 0.11414 | 0.11414 | 0.25312 | direct, strong, competitor, special |
| AQ/ordinary/4614655 | 345.4165 | 136.8960 | 360.8540 | 185.8750 | 41.4380 | special | 0.11483 | 0.11483 | 0.37937 | direct, strong, competitor, special |
| AR/ordinary/4771048 | 1733.1670 | 348.2085 | 380.8125 | 340.7915 | 318.2290 | special | 0.83566 | 0.83566 | 0.91438 | strong, competitor, special |
| AR/ordinary/4614655 | 1614.1670 | 296.0415 | 313.6045 | 286.5415 | 264.8335 | special | 0.84448 | 0.84448 | 0.94400 | strong, competitor, special |
| AS/ordinary/4771048 | 46.2915 | 83.5205 | 71.1455 | 40.7920 | 39.8125 | special | 0.55959 | 0.55959 | 0.65066 | direct, competitor, special |
| AS/ordinary/4614655 | 64.3540 | 92.4580 | 71.8545 | 40.6875 | 53.9375 | competitor | 0.56625 | 0.75065 | 0.89562 | direct, competitor, special |
| AT/ordinary/4771048 | 102.4585 | 105.6875 | 96.4165 | 40.2910 | 48.2915 | competitor | 0.41788 | 0.50086 | 1.06267 | competitor, special |
| AT/ordinary/4614655 | 101.7495 | 91.4170 | 90.5005 | 34.3960 | 40.6665 | competitor | 0.38006 | 0.44935 | 1.01013 | competitor, special |
| AU/ordinary/4771048 | 499.4790 | 92.7290 | 16.4585 | 10.7085 | 8.5415 | special | 0.51897 | 0.51897 | 5.63411 | competitor, special |
| AU/ordinary/4614655 | 557.1040 | 101.6045 | 16.9170 | 10.9585 | 8.8960 | special | 0.52586 | 0.52586 | 6.00606 | competitor, special |
| AV/ordinary/4771048 | 214.5000 | 80.9790 | 82.7290 | 60.0420 | 63.2290 | competitor | 0.72577 | 0.76429 | 0.97885 | strong, competitor, special |
| AV/ordinary/4614655 | 185.3755 | 82.4585 | 76.6665 | 58.8955 | 63.3130 | competitor | 0.76820 | 0.82582 | 1.07555 | competitor, special |
| AW/ordinary/4771048 | 189.0415 | 212.4170 | 150.6250 | 127.6250 | 34.8130 | special | 0.23112 | 0.23112 | 1.25505 | competitor, special |
| AW/ordinary/4614655 | 201.8125 | 231.2705 | 85.1455 | 75.6665 | 33.6875 | special | 0.39565 | 0.39565 | 2.37021 | competitor, special |
| AX/ordinary/4771048 | 2508.3335 | 216.1665 | 273.4795 | 254.6460 | 128.8955 | special | 0.47132 | 0.47132 | 0.79043 | strong, competitor, special |
| AX/ordinary/4614655 | 1689.9790 | 174.2290 | 191.4375 | 178.0210 | 110.6875 | special | 0.57819 | 0.57819 | 0.91011 | strong, competitor, special |
| AY/ordinary/4771048 | 220.3955 | 191.1460 | 133.4790 | 98.3955 | 69.7495 | special | 0.52255 | 0.52255 | 1.43203 | competitor, special |
| AY/ordinary/4614655 | 196.8120 | 168.2500 | 111.9375 | 60.4795 | 42.2710 | special | 0.37763 | 0.37763 | 1.50307 | competitor, special |
| AZ/ordinary/4771048 | 687.8330 | 403.2295 | 409.6040 | 419.8125 | 112.9790 | special | 0.27582 | 0.27582 | 0.98444 | strong, special |
| AZ/ordinary/4614655 | 690.7080 | 399.6035 | 408.7495 | 405.0835 | 111.7290 | special | 0.27334 | 0.27334 | 0.97762 | strong, competitor, special |
| BA/ordinary/4771048 | 350.3955 | 207.9580 | 371.3750 | 146.9580 | 41.8960 | special | 0.11281 | 0.11281 | 0.55997 | direct, strong, competitor, special |
| BA/ordinary/4614655 | 349.8335 | 205.3120 | 387.2710 | 151.5625 | 43.2080 | special | 0.11157 | 0.11157 | 0.53015 | direct, strong, competitor, special |
| BB/ordinary/4771048 | 675.2710 | 510.9380 | 265.0835 | 491.2920 | 439.4375 | special | 1.65773 | 1.65773 | 1.92746 | none |
| BB/ordinary/4614655 | 536.7500 | 473.2920 | 353.7915 | 731.6045 | 359.5415 | special | 1.01625 | 1.01625 | 1.33777 | none |
| BC/ordinary/4771048 | 304.7710 | 95.7295 | 64.0625 | 37.2920 | 52.7710 | competitor | 0.58212 | 0.82374 | 1.49431 | competitor, special |
| BC/ordinary/4614655 | 343.6870 | 93.3545 | 64.4165 | 37.8545 | 50.6875 | competitor | 0.58765 | 0.78687 | 1.44923 | competitor, special |
| BD/ordinary/4771048 | 75.4375 | 31.0420 | 28.8750 | 24.5205 | 22.7715 | special | 0.78862 | 0.78862 | 1.07505 | competitor, special |
| BD/ordinary/4614655 | 71.5830 | 30.9165 | 27.6040 | 23.3960 | 21.5630 | special | 0.78115 | 0.78115 | 1.12000 | competitor, special |
| BE/ordinary/4771048 | 781.5000 | 220.2915 | 104.9375 | 98.3125 | 91.6880 | special | 0.87374 | 0.87374 | 2.09926 | competitor, special |
| BE/ordinary/4614655 | 734.6875 | 156.9795 | 92.7500 | 85.4590 | 79.8960 | special | 0.86141 | 0.86141 | 1.69250 | competitor, special |
| BF/ordinary/4771048 | 66.4380 | 45.2500 | 44.1455 | 11.5000 | 12.3125 | competitor | 0.26050 | 0.27891 | 1.02502 | competitor, special |
| BF/ordinary/4614655 | 68.0835 | 62.7915 | 62.5000 | 18.9790 | 20.5410 | competitor | 0.30366 | 0.32866 | 1.00466 | competitor, special |
| BG/ordinary/4771048 | 218.9585 | 223.7500 | 237.3330 | 198.0000 | 30.7915 | special | 0.12974 | 0.12974 | 0.92258 | direct, strong, competitor, special |
| BG/ordinary/4614655 | 214.1870 | 203.5830 | 214.7080 | 186.8750 | 35.0415 | special | 0.16321 | 0.16321 | 0.94819 | direct, strong, competitor, special |
| BH/ordinary/4771048 | 532.2295 | 134.7290 | 86.6665 | 67.5835 | 53.1250 | special | 0.61298 | 0.61298 | 1.55457 | competitor, special |
| BH/ordinary/4614655 | 260.2500 | 114.2705 | 81.1455 | 52.6250 | 45.3130 | special | 0.55842 | 0.55842 | 1.40822 | competitor, special |
| BI/ordinary/4771048 | 749.6460 | 255.6665 | 787.7915 | 773.1665 | 148.3960 | special | 0.18837 | 0.18837 | 0.32454 | direct, strong, competitor, special |
| BI/ordinary/4614655 | 750.9170 | 147.2500 | 813.0625 | 787.2915 | 158.9375 | strong | 0.18111 | 0.19548 | 0.18111 | direct, strong, competitor, special |
| BJ/ordinary/4771048 | 375.3335 | 392.9375 | 212.7920 | 158.4590 | 68.7710 | special | 0.32318 | 0.32318 | 1.76385 | competitor, special |
| BJ/ordinary/4614655 | 384.2080 | 429.5420 | 215.7920 | 158.8335 | 74.0415 | special | 0.34312 | 0.34312 | 1.78046 | competitor, special |
| BK/ordinary/4771048 | 642.8750 | 120.2085 | 111.4790 | 49.9165 | 31.7505 | special | 0.28481 | 0.28481 | 1.07831 | competitor, special |
| BK/ordinary/4614655 | 699.7920 | 108.3335 | 99.6455 | 41.0620 | 31.6245 | special | 0.31737 | 0.31737 | 1.08719 | competitor, special |
| BL/ordinary/4771048 | 911.4790 | 777.7915 | 357.6665 | 286.9795 | 270.1250 | special | 0.75524 | 0.75524 | 2.17463 | competitor, special |
| BL/ordinary/4614655 | 734.5835 | 574.1875 | 313.7920 | 252.3540 | 216.2495 | special | 0.68915 | 0.68915 | 1.82983 | competitor, special |
| BM/ordinary/4771048 | 409.6455 | 355.7295 | 100.3545 | 64.0835 | 41.1455 | special | 0.41000 | 0.41000 | 3.54473 | competitor, special |
| BM/ordinary/4614655 | 444.8545 | 349.9380 | 171.5210 | 113.2085 | 70.4170 | special | 0.41054 | 0.41054 | 2.04020 | competitor, special |
| BN/ordinary/4771048 | 155.9790 | 156.6875 | 162.9165 | 140.0830 | 102.6455 | special | 0.63005 | 0.63005 | 0.95742 | direct, strong, competitor, special |
| BN/ordinary/4614655 | 152.3120 | 149.4380 | 156.0415 | 137.5415 | 103.2710 | special | 0.66182 | 0.66182 | 0.95768 | direct, strong, competitor, special |
| BO/ordinary/4771048 | 31.6670 | 72.6250 | 6.6250 | 17.3955 | 13.6040 | special | 2.05343 | 2.05343 | 4.77992 | none |
| BO/ordinary/4614655 | 18.8540 | 94.4375 | 11.9375 | 18.3750 | 14.2705 | special | 1.19543 | 1.19543 | 1.57939 | none |
| BP/ordinary/4771048 | 531.6045 | 64.1455 | 41.2710 | 62.5005 | 12.0415 | special | 0.29177 | 0.29177 | 1.55425 | special |
| BP/ordinary/4614655 | 548.7080 | 59.8335 | 36.7915 | 71.9580 | 12.0410 | special | 0.32728 | 0.32728 | 1.62629 | special |
| BQ/ordinary/4771048 | 557.8960 | 330.8125 | 297.3125 | 297.8120 | 44.5420 | special | 0.14982 | 0.14982 | 1.11268 | special |
| BQ/ordinary/4614655 | 537.2715 | 326.6465 | 299.3125 | 294.2915 | 44.5205 | special | 0.14874 | 0.14874 | 1.09132 | competitor, special |
| BR/ordinary/4771048 | 200.8125 | 41.4370 | 18.4370 | 20.1670 | 20.6460 | competitor | 1.09383 | 1.11981 | 2.24749 | none |
| BR/ordinary/4614655 | 202.6455 | 41.7710 | 19.5005 | 19.9790 | 21.8125 | competitor | 1.02454 | 1.11856 | 2.14205 | none |
| BS/ordinary/4771048 | 437.9790 | 225.5415 | 204.2705 | 147.6455 | 85.0210 | special | 0.41622 | 0.41622 | 1.10413 | competitor, special |
| BS/ordinary/4614655 | 480.0415 | 265.2290 | 245.0410 | 159.7085 | 89.2290 | special | 0.36414 | 0.36414 | 1.08239 | competitor, special |
| BT/ordinary/4771048 | 205.9170 | 132.5625 | 156.2705 | 104.2085 | 171.5625 | competitor | 0.66685 | 1.09786 | 0.84829 | strong, competitor |
| BT/ordinary/4614655 | 201.6245 | 136.2295 | 154.3125 | 103.9795 | 169.2710 | competitor | 0.67382 | 1.09694 | 0.88282 | strong, competitor |
| BU/ordinary/4771048 | 619.7505 | 456.6460 | 632.1250 | 248.1250 | 143.1250 | special | 0.22642 | 0.22642 | 0.72240 | direct, strong, competitor, special |
| BU/ordinary/4614655 | 599.2290 | 368.7915 | 610.1460 | 240.3335 | 130.9375 | special | 0.21460 | 0.21460 | 0.60443 | direct, strong, competitor, special |
| BV/ordinary/4771048 | 819.1665 | 133.0210 | 96.9785 | 99.8955 | 53.7500 | special | 0.55425 | 0.55425 | 1.37165 | special |
| BV/ordinary/4614655 | 960.0205 | 149.2500 | 105.6870 | 106.8125 | 55.0830 | special | 0.52119 | 0.52119 | 1.41219 | special |
| BW/ordinary/4771048 | 58.7085 | 427.7085 | 55.0210 | 124.4170 | 167.7295 | direct | 1.06702 | 3.04846 | 1.06702 | none |
| BW/ordinary/4614655 | 77.6665 | 473.4590 | 78.4995 | 157.1875 | 170.4790 | direct | 0.98939 | 2.17172 | 0.98939 | direct |
| BX/ordinary/4771048 | 139.4580 | 52.2500 | 10.4380 | 7.4375 | 12.1040 | competitor | 0.71254 | 1.15961 | 5.00575 | competitor |
| BX/ordinary/4614655 | 135.0625 | 51.7080 | 10.5625 | 6.8750 | 11.5630 | competitor | 0.65089 | 1.09472 | 4.89543 | competitor |
| BY/ordinary/4771048 | 496.8960 | 61.8750 | 62.4375 | 62.8750 | 61.8750 | strong | 0.99099 | 0.99099 | 0.99099 | strong, special |
| BY/ordinary/4614655 | 457.6670 | 59.3960 | 60.7290 | 65.6875 | 60.9790 | strong | 0.97805 | 1.00412 | 0.97805 | strong |
| BZ/ordinary/4771048 | 1236.2920 | 491.5625 | 190.6665 | 124.0625 | 81.9585 | special | 0.42985 | 0.42985 | 2.57813 | competitor, special |
| BZ/ordinary/4614655 | 1067.0835 | 414.0630 | 165.9375 | 85.9370 | 57.0205 | special | 0.34363 | 0.34363 | 2.49529 | competitor, special |
| CA/ordinary/4771048 | 727.0625 | 193.8755 | 141.8540 | 89.0835 | 92.8125 | competitor | 0.62799 | 0.65428 | 1.36673 | competitor, special |
| CA/ordinary/4614655 | 604.6040 | 182.7290 | 134.7920 | 83.3755 | 91.0840 | competitor | 0.61855 | 0.67574 | 1.35564 | competitor, special |
| CB/ordinary/4771048 | 246.1455 | 107.9585 | 84.0835 | 56.9165 | 68.8750 | competitor | 0.67690 | 0.81913 | 1.28394 | competitor, special |
| CB/ordinary/4614655 | 240.5835 | 105.9165 | 83.2500 | 51.5830 | 63.3125 | competitor | 0.61962 | 0.76051 | 1.27227 | competitor, special |
| CC/ordinary/4771048 | 231.7285 | 46.0630 | 32.8335 | 28.6875 | 16.0000 | special | 0.48731 | 0.48731 | 1.40293 | competitor, special |
| CC/ordinary/4614655 | 250.8540 | 44.8335 | 30.5000 | 27.4585 | 15.1250 | special | 0.49590 | 0.49590 | 1.46995 | competitor, special |
| CD/ordinary/4771048 | 94.6040 | 80.2295 | 63.4165 | 72.2920 | 56.2500 | special | 0.88699 | 0.88699 | 1.26512 | special |
| CD/ordinary/4614655 | 89.8960 | 91.0840 | 57.4580 | 65.6665 | 52.4790 | special | 0.91335 | 0.91335 | 1.56455 | special |
| CE/ordinary/4771048 | 86.1460 | 82.3750 | 125.7085 | 88.6880 | 29.6045 | special | 0.23550 | 0.23550 | 0.65529 | direct, strong, competitor, special |
| CE/ordinary/4614655 | 78.8125 | 78.3750 | 123.6660 | 84.8540 | 26.2920 | special | 0.21260 | 0.21260 | 0.63376 | direct, strong, competitor, special |
| CF/ordinary/4771048 | 235.9380 | 94.7085 | 68.3335 | 62.7710 | 14.0835 | special | 0.20610 | 0.20610 | 1.38597 | competitor, special |
| CF/ordinary/4614655 | 225.5415 | 90.5000 | 66.8335 | 57.8960 | 12.7500 | special | 0.19077 | 0.19077 | 1.35411 | competitor, special |
| CG/ordinary/4771048 | 741.9585 | 600.8750 | 580.7080 | 263.6665 | 509.6875 | competitor | 0.45404 | 0.87770 | 1.03473 | competitor, special |
| CG/ordinary/4614655 | 749.3335 | 536.3335 | 546.8960 | 261.0835 | 497.3960 | competitor | 0.47739 | 0.90949 | 0.98069 | strong, competitor, special |
| CH/ordinary/4771048 | 5498.1250 | 267.9165 | 247.5210 | 241.1670 | 38.7500 | special | 0.15655 | 0.15655 | 1.08240 | competitor, special |
| CH/ordinary/4614655 | 5078.2290 | 238.8335 | 226.9380 | 214.6255 | 38.1670 | special | 0.16818 | 0.16818 | 1.05242 | competitor, special |
| CI/ordinary/4771048 | 589.6460 | 89.8960 | 82.5005 | 97.1460 | 28.0625 | special | 0.34015 | 0.34015 | 1.08964 | special |
| CI/ordinary/4614655 | 597.3960 | 120.2290 | 94.6670 | 130.9785 | 34.3125 | special | 0.36245 | 0.36245 | 1.27002 | special |
| CJ/ordinary/4771048 | 291.7505 | 134.1870 | 134.3755 | 58.1250 | 40.1040 | special | 0.29845 | 0.29845 | 0.99860 | strong, competitor, special |
| CJ/ordinary/4614655 | 290.8330 | 135.3125 | 140.4795 | 58.4165 | 39.9790 | special | 0.28459 | 0.28459 | 0.96322 | strong, competitor, special |
| CK/ordinary/4771048 | 197.3125 | 162.2080 | 170.8955 | 51.9370 | 46.7290 | special | 0.27344 | 0.27344 | 0.94916 | strong, competitor, special |
| CK/ordinary/4614655 | 184.4795 | 150.4165 | 157.6250 | 45.9170 | 43.3960 | special | 0.27531 | 0.27531 | 0.95427 | strong, competitor, special |
| CL/ordinary/4771048 | 304.0835 | 225.5005 | 125.5000 | 70.7290 | 69.6465 | special | 0.55495 | 0.55495 | 1.79682 | competitor, special |
| CL/ordinary/4614655 | 291.6040 | 212.4790 | 94.2505 | 56.0625 | 54.4375 | special | 0.57758 | 0.57758 | 2.25441 | competitor, special |
| CM/ordinary/4771048 | 169.0005 | 194.0000 | 212.5000 | 105.0415 | 104.8540 | special | 0.49343 | 0.49343 | 0.79530 | direct, strong, competitor, special |
| CM/ordinary/4614655 | 161.2290 | 184.0625 | 198.4165 | 111.1250 | 99.1045 | special | 0.49948 | 0.49948 | 0.81258 | direct, strong, competitor, special |
| CN/ordinary/4771048 | 182.5000 | 121.5420 | 100.7915 | 26.4585 | 25.9370 | special | 0.25733 | 0.25733 | 1.20588 | competitor, special |
| CN/ordinary/4614655 | 187.7290 | 143.8535 | 127.4165 | 36.7505 | 36.0210 | special | 0.28270 | 0.28270 | 1.12900 | competitor, special |
| CO/ordinary/4771048 | 136.2085 | 19.7080 | 18.0625 | 7.7500 | 7.7080 | special | 0.42674 | 0.42674 | 1.09110 | competitor, special |
| CO/ordinary/4614655 | 127.8540 | 14.4170 | 14.5000 | 5.6250 | 5.4375 | special | 0.37500 | 0.37500 | 0.99428 | strong, competitor, special |
| CP/ordinary/4771048 | 475.6875 | 15.3960 | 29.4790 | 13.2710 | 19.0415 | competitor | 0.45018 | 0.64593 | 0.52227 | strong, competitor, special |
| CP/ordinary/4614655 | 193.1665 | 18.0835 | 22.4375 | 8.3125 | 20.7505 | competitor | 0.37047 | 0.92481 | 0.80595 | strong, competitor, special |
| CQ/ordinary/4771048 | 217.3955 | 281.7090 | 234.5000 | 52.4380 | 50.0620 | special | 0.21348 | 0.21348 | 0.92706 | direct, competitor, special |
| CQ/ordinary/4614655 | 235.7290 | 304.8960 | 263.1875 | 55.3125 | 53.6665 | special | 0.20391 | 0.20391 | 0.89567 | direct, competitor, special |
| CR/ordinary/4771048 | 94.2295 | 82.5625 | 35.9995 | 22.4170 | 11.5625 | special | 0.32119 | 0.32119 | 2.29343 | competitor, special |
| CR/ordinary/4614655 | 96.2500 | 83.0840 | 35.5420 | 21.9585 | 11.6245 | special | 0.32706 | 0.32706 | 2.33763 | competitor, special |
| CS/ordinary/4771048 | 455.5630 | 523.8335 | 490.6875 | 459.9790 | 67.1665 | special | 0.13688 | 0.13688 | 0.92842 | direct, competitor, special |
| CS/ordinary/4614655 | 442.6670 | 505.3125 | 461.4170 | 426.9580 | 77.4795 | special | 0.16792 | 0.16792 | 0.95936 | direct, competitor, special |
| CT/ordinary/4771048 | 2158.5415 | 520.3540 | 309.8540 | 654.0415 | 356.3955 | special | 1.15020 | 1.15020 | 1.67935 | none |
| CT/ordinary/4614655 | 2073.0000 | 765.5835 | 568.4795 | 630.1460 | 331.4170 | special | 0.58299 | 0.58299 | 1.34672 | special |
| CU/ordinary/4771048 | 338.7915 | 213.7705 | 120.8540 | 94.7085 | 93.5835 | special | 0.77435 | 0.77435 | 1.76883 | competitor, special |
| CU/ordinary/4614655 | 290.7710 | 187.0210 | 106.8960 | 84.2295 | 81.9375 | special | 0.76652 | 0.76652 | 1.74956 | competitor, special |

### 3.15 · ordinary · microseconds per job

| Job | Direct | Strong | Opt | Rival | Special | Fastest label | Fastest/Opt | Special/Opt | Base/Opt | Faster methods |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A/ordinary/4771048 | 86.3535 | 45.5210 | 45.4790 | 39.3335 | 69.5415 | competitor | 0.86487 | 1.52909 | 1.00092 | competitor |
| A/ordinary/4614655 | 80.5420 | 38.6045 | 40.0210 | 32.3755 | 57.3125 | competitor | 0.80896 | 1.43206 | 0.96461 | strong, competitor |
| B/ordinary/4771048 | 190.4375 | 181.4580 | 100.7290 | 88.5835 | 64.6250 | special | 0.64157 | 0.64157 | 1.80145 | competitor, special |
| B/ordinary/4614655 | 169.9580 | 159.3330 | 89.2295 | 81.7495 | 59.1670 | special | 0.66309 | 0.66309 | 1.78565 | competitor, special |
| C/ordinary/4771048 | 75.0835 | 32.8335 | 36.3750 | 13.6875 | 13.3125 | special | 0.36598 | 0.36598 | 0.90264 | strong, competitor, special |
| C/ordinary/4614655 | 84.9170 | 22.7915 | 32.7705 | 11.6670 | 10.9795 | special | 0.33504 | 0.33504 | 0.69549 | strong, competitor, special |
| D/ordinary/4771048 | 35.7500 | 69.9580 | 72.1875 | 61.6040 | 17.8125 | special | 0.24675 | 0.24675 | 0.49524 | direct, strong, competitor, special |
| D/ordinary/4614655 | 35.1670 | 68.3755 | 71.4165 | 60.5625 | 17.2915 | special | 0.24212 | 0.24212 | 0.49242 | direct, strong, competitor, special |
| E/ordinary/4771048 | 113.4370 | 62.3750 | 89.7290 | 44.2500 | 33.8960 | special | 0.37776 | 0.37776 | 0.69515 | strong, competitor, special |
| E/ordinary/4614655 | 102.1665 | 56.0835 | 79.0625 | 40.2915 | 29.8960 | special | 0.37813 | 0.37813 | 0.70936 | strong, competitor, special |
| F/ordinary/4771048 | 214.5210 | 79.5630 | 97.0830 | 80.0205 | 102.4375 | strong | 0.81954 | 1.05515 | 0.81954 | strong, competitor |
| F/ordinary/4614655 | 218.4795 | 88.3960 | 105.8540 | 78.2500 | 71.6670 | special | 0.67704 | 0.67704 | 0.83507 | strong, competitor, special |
| G/ordinary/4771048 | 248.4790 | 69.7915 | 69.6460 | 287.5000 | 67.4580 | special | 0.96858 | 0.96858 | 1.00209 | special |
| G/ordinary/4614655 | 237.3960 | 60.7915 | 59.2920 | 275.3955 | 56.7915 | special | 0.95783 | 0.95783 | 1.02529 | special |
| H/ordinary/4771048 | 831.8335 | 304.7080 | 143.6460 | 69.9580 | 69.7295 | special | 0.48543 | 0.48543 | 2.12124 | competitor, special |
| H/ordinary/4614655 | 701.5420 | 257.6870 | 115.9165 | 179.2920 | 59.3750 | special | 0.51222 | 0.51222 | 2.22304 | special |
| I/ordinary/4771048 | 77.3960 | 15.5205 | 12.8750 | 13.7505 | 21.9580 | competitor | 1.06800 | 1.70548 | 1.20548 | none |
| I/ordinary/4614655 | 62.1040 | 16.6045 | 13.4585 | 13.1455 | 22.6455 | competitor | 0.97674 | 1.68262 | 1.23376 | competitor |
| J/ordinary/4771048 | 361.8125 | 197.5630 | 133.6455 | 197.1250 | 66.9375 | special | 0.50086 | 0.50086 | 1.47826 | special |
| J/ordinary/4614655 | 351.0835 | 201.9590 | 112.8335 | 165.2290 | 61.4585 | special | 0.54468 | 0.54468 | 1.78989 | special |
| K/ordinary/4771048 | 965.1455 | 552.7295 | 551.0210 | 949.6455 | 279.4170 | special | 0.50709 | 0.50709 | 1.00310 | special |
| K/ordinary/4614655 | 925.4375 | 544.1040 | 544.8125 | 959.6255 | 253.8955 | special | 0.46602 | 0.46602 | 0.99870 | strong, special |
| L/ordinary/4771048 | 129.3960 | 70.8545 | 31.7080 | 22.8750 | 19.6045 | special | 0.61828 | 0.61828 | 2.23459 | competitor, special |
| L/ordinary/4614655 | 137.7505 | 73.8330 | 34.8750 | 24.2080 | 19.7710 | special | 0.56691 | 0.56691 | 2.11708 | competitor, special |
| M/ordinary/4771048 | 455.6670 | 239.9795 | 24.4165 | 27.0835 | 9.7295 | special | 0.39848 | 0.39848 | 9.82858 | special |
| M/ordinary/4614655 | 456.6875 | 242.6255 | 22.4380 | 22.2290 | 7.2295 | special | 0.32220 | 0.32220 | 10.81315 | competitor, special |
| N/ordinary/4771048 | 400.0415 | 14.5625 | 14.9580 | 8.8330 | 4.6045 | special | 0.30783 | 0.30783 | 0.97356 | strong, competitor, special |
| N/ordinary/4614655 | 406.6045 | 14.3750 | 15.2920 | 9.1870 | 4.4370 | special | 0.29015 | 0.29015 | 0.94003 | strong, competitor, special |
| O/ordinary/4771048 | 109.2290 | 96.8335 | 59.2085 | 11.8330 | 12.5205 | competitor | 0.19985 | 0.21146 | 1.63547 | competitor, special |
| O/ordinary/4614655 | 107.3745 | 95.2500 | 58.5630 | 11.1660 | 11.7295 | competitor | 0.19067 | 0.20029 | 1.62645 | competitor, special |
| P/ordinary/4771048 | 285.5625 | 152.9790 | 193.8955 | 40.9375 | 53.3330 | competitor | 0.21113 | 0.27506 | 0.78898 | strong, competitor, special |
| P/ordinary/4614655 | 277.2495 | 146.8335 | 182.8125 | 40.0000 | 50.1460 | competitor | 0.21880 | 0.27430 | 0.80319 | strong, competitor, special |
| Q/ordinary/4771048 | 52.3120 | 78.6665 | 57.9375 | 53.1245 | 72.0000 | direct | 0.90290 | 1.24272 | 0.90290 | direct, competitor |
| Q/ordinary/4614655 | 61.7500 | 90.3540 | 70.5000 | 63.2710 | 82.6455 | direct | 0.87589 | 1.17228 | 0.87589 | direct, competitor |
| R/ordinary/4771048 | 261.3540 | 58.8125 | 51.5625 | 26.0205 | 31.3750 | competitor | 0.50464 | 0.60848 | 1.14061 | competitor, special |
| R/ordinary/4614655 | 189.9585 | 48.1460 | 40.6250 | 19.1665 | 23.5625 | competitor | 0.47179 | 0.58000 | 1.18513 | competitor, special |
| S/ordinary/4771048 | 385.6880 | 130.3335 | 515.6045 | 145.8540 | 281.0625 | strong | 0.25278 | 0.54511 | 0.25278 | direct, strong, competitor, special |
| S/ordinary/4614655 | 427.6040 | 255.0000 | 525.8750 | 213.1250 | 351.5210 | competitor | 0.40528 | 0.66845 | 0.48491 | direct, strong, competitor, special |
| T/ordinary/4771048 | 699.5835 | 355.8540 | 291.3545 | 246.1670 | 120.7290 | special | 0.41437 | 0.41437 | 1.22138 | competitor, special |
| T/ordinary/4614655 | 622.9165 | 276.5420 | 271.0000 | 223.0415 | 98.1670 | special | 0.36224 | 0.36224 | 1.02045 | competitor, special |
| U/ordinary/4771048 | 428.0835 | 203.7500 | 292.8755 | 116.2915 | 115.5005 | special | 0.39437 | 0.39437 | 0.69569 | strong, competitor, special |
| U/ordinary/4614655 | 441.0830 | 144.3960 | 260.8335 | 108.7915 | 107.0830 | special | 0.41054 | 0.41054 | 0.55359 | strong, competitor, special |
| V/ordinary/4771048 | 350.7920 | 332.7295 | 367.3125 | 44.0830 | 45.5415 | competitor | 0.12001 | 0.12399 | 0.90585 | direct, strong, competitor, special |
| V/ordinary/4614655 | 340.5210 | 396.4165 | 364.2710 | 44.0835 | 44.2710 | competitor | 0.12102 | 0.12153 | 0.93480 | direct, competitor, special |
| W/ordinary/4771048 | 308.7500 | 173.1455 | 256.9585 | 148.2915 | 155.3125 | competitor | 0.57710 | 0.60443 | 0.67383 | strong, competitor, special |
| W/ordinary/4614655 | 351.8125 | 211.3125 | 288.2085 | 165.3750 | 188.0415 | competitor | 0.57380 | 0.65245 | 0.73319 | strong, competitor, special |
| X/ordinary/4771048 | 155.1880 | 112.3955 | 135.6045 | 154.0620 | 34.8750 | special | 0.25718 | 0.25718 | 0.82885 | strong, special |
| X/ordinary/4614655 | 156.3755 | 106.9590 | 130.5835 | 142.4375 | 33.6660 | special | 0.25781 | 0.25781 | 0.81909 | strong, special |
| Y/ordinary/4771048 | 767.8960 | 217.0420 | 131.7295 | 150.9790 | 206.7500 | competitor | 1.14613 | 1.56950 | 1.64763 | none |
| Y/ordinary/4614655 | 768.6250 | 244.7500 | 143.3130 | 155.2710 | 219.7920 | competitor | 1.08344 | 1.53365 | 1.70780 | none |
| Z/ordinary/4771048 | 745.2920 | 412.5835 | 230.2705 | 96.8745 | 123.6670 | competitor | 0.42070 | 0.53705 | 1.79173 | competitor, special |
| Z/ordinary/4614655 | 837.5000 | 397.1250 | 229.2295 | 99.1250 | 138.5835 | competitor | 0.43243 | 0.60456 | 1.73243 | competitor, special |
| AA/ordinary/4771048 | 187.6040 | 72.4995 | 189.6250 | 53.7290 | 12.5210 | special | 0.06603 | 0.06603 | 0.38233 | direct, strong, competitor, special |
| AA/ordinary/4614655 | 197.3960 | 43.2710 | 20.7290 | 59.5210 | 14.1040 | special | 0.68040 | 0.68040 | 2.08746 | special |
| AB/ordinary/4771048 | 383.9790 | 119.3960 | 224.7290 | 101.2080 | 77.2085 | special | 0.34356 | 0.34356 | 0.53129 | strong, competitor, special |
| AB/ordinary/4614655 | 403.7505 | 123.2085 | 231.9790 | 99.1665 | 77.0835 | special | 0.33229 | 0.33229 | 0.53112 | strong, competitor, special |
| AC/ordinary/4771048 | 75.8125 | 78.9165 | 88.7290 | 76.5210 | 43.8955 | special | 0.49471 | 0.49471 | 0.85443 | direct, strong, competitor, special |
| AC/ordinary/4614655 | 70.2080 | 72.7915 | 79.8540 | 77.6250 | 39.4165 | special | 0.49361 | 0.49361 | 0.87920 | direct, strong, competitor, special |
| AD/ordinary/4771048 | 258.6460 | 134.0000 | 27.4795 | 15.5620 | 13.9165 | special | 0.50643 | 0.50643 | 4.87636 | competitor, special |
| AD/ordinary/4614655 | 252.8745 | 118.9375 | 23.4375 | 13.3125 | 11.8545 | special | 0.50579 | 0.50579 | 5.07467 | competitor, special |
| AE/ordinary/4771048 | 37.6875 | 65.5835 | 100.6045 | 66.4165 | 23.6875 | special | 0.23545 | 0.23545 | 0.37461 | direct, strong, competitor, special |
| AE/ordinary/4614655 | 47.6875 | 84.3960 | 100.7710 | 75.7085 | 27.0000 | special | 0.26793 | 0.26793 | 0.47323 | direct, strong, competitor, special |
| AF/ordinary/4771048 | 229.1040 | 150.6875 | 115.3755 | 81.4585 | 35.0625 | special | 0.30390 | 0.30390 | 1.30606 | competitor, special |
| AF/ordinary/4614655 | 217.0830 | 139.3330 | 129.9375 | 101.7705 | 36.0210 | special | 0.27722 | 0.27722 | 1.07231 | competitor, special |
| AG/ordinary/4771048 | 709.1670 | 289.4580 | 272.4375 | 187.9375 | 179.0835 | special | 0.65734 | 0.65734 | 1.06247 | competitor, special |
| AG/ordinary/4614655 | 553.4165 | 219.4170 | 194.3335 | 124.1665 | 113.9375 | special | 0.58630 | 0.58630 | 1.12907 | competitor, special |
| AH/ordinary/4771048 | 657.4580 | 172.7915 | 160.8955 | 40.8540 | 133.2920 | competitor | 0.25392 | 0.82844 | 1.07394 | competitor, special |
| AH/ordinary/4614655 | 718.0835 | 189.7080 | 147.0830 | 38.9375 | 151.4170 | competitor | 0.26473 | 1.02947 | 1.28980 | competitor |
| AI/ordinary/4771048 | 156.3960 | 148.8750 | 215.9170 | 239.1880 | 31.2085 | special | 0.14454 | 0.14454 | 0.68950 | direct, strong, special |
| AI/ordinary/4614655 | 154.9795 | 148.1245 | 206.4580 | 240.6670 | 32.6245 | special | 0.15802 | 0.15802 | 0.71746 | direct, strong, special |
| AJ/ordinary/4771048 | 220.3960 | 274.5620 | 245.7500 | 188.5205 | 48.2500 | special | 0.19634 | 0.19634 | 0.89683 | direct, competitor, special |
| AJ/ordinary/4614655 | 211.6255 | 271.3545 | 246.2915 | 179.4585 | 37.2705 | special | 0.15133 | 0.15133 | 0.85925 | direct, competitor, special |
| AK/ordinary/4771048 | 370.9790 | 287.5835 | 138.6045 | 306.3745 | 107.8335 | special | 0.77799 | 0.77799 | 2.07485 | special |
| AK/ordinary/4614655 | 386.5620 | 317.9790 | 161.0625 | 316.2500 | 103.5415 | special | 0.64287 | 0.64287 | 1.97426 | special |
| AL/ordinary/4771048 | 662.9370 | 115.7910 | 38.0625 | 26.9995 | 18.4165 | special | 0.48385 | 0.48385 | 3.04213 | competitor, special |
| AL/ordinary/4614655 | 546.0835 | 90.3750 | 27.5005 | 16.5410 | 12.7080 | special | 0.46210 | 0.46210 | 3.28630 | competitor, special |
| AM/ordinary/4771048 | 182.1875 | 129.5835 | 225.4585 | 68.9170 | 35.0205 | special | 0.15533 | 0.15533 | 0.57476 | direct, strong, competitor, special |
| AM/ordinary/4614655 | 178.8955 | 134.0210 | 206.1665 | 63.8330 | 28.6875 | special | 0.13915 | 0.13915 | 0.65006 | direct, strong, competitor, special |
| AN/ordinary/4771048 | 155.0415 | 155.7915 | 162.8960 | 96.5415 | 67.7080 | special | 0.41565 | 0.41565 | 0.95178 | direct, strong, competitor, special |
| AN/ordinary/4614655 | 145.3125 | 144.8330 | 157.3540 | 93.9790 | 68.3960 | special | 0.43466 | 0.43466 | 0.92043 | direct, strong, competitor, special |
| AO/ordinary/4771048 | 320.0830 | 73.6665 | 37.4785 | 11.3955 | 9.9165 | special | 0.26459 | 0.26459 | 1.96557 | competitor, special |
| AO/ordinary/4614655 | 315.8750 | 73.2705 | 34.8125 | 10.0625 | 10.0625 | competitor | 0.28905 | 0.28905 | 2.10472 | competitor, special |
| AP/ordinary/4771048 | 278.7500 | 225.2290 | 280.3535 | 200.0415 | 31.7085 | special | 0.11310 | 0.11310 | 0.80338 | direct, strong, competitor, special |
| AP/ordinary/4614655 | 220.2915 | 192.1665 | 233.6455 | 174.7710 | 32.8955 | special | 0.14079 | 0.14079 | 0.82247 | direct, strong, competitor, special |
| AQ/ordinary/4771048 | 234.2915 | 76.0005 | 248.0205 | 75.5835 | 42.2920 | special | 0.17052 | 0.17052 | 0.30643 | direct, strong, competitor, special |
| AQ/ordinary/4614655 | 246.7295 | 114.9375 | 253.7500 | 112.5630 | 43.3750 | special | 0.17094 | 0.17094 | 0.45296 | direct, strong, competitor, special |
| AR/ordinary/4771048 | 1646.4585 | 358.8330 | 388.6875 | 343.7915 | 282.6460 | special | 0.72718 | 0.72718 | 0.92319 | strong, competitor, special |
| AR/ordinary/4614655 | 1656.9785 | 399.1040 | 397.8960 | 444.3545 | 251.7710 | special | 0.63276 | 0.63276 | 1.00304 | special |
| AS/ordinary/4771048 | 45.5205 | 74.3960 | 62.6250 | 32.4790 | 36.5415 | competitor | 0.51863 | 0.58350 | 0.72687 | direct, competitor, special |
| AS/ordinary/4614655 | 65.1875 | 84.0835 | 63.5005 | 33.7090 | 52.9165 | competitor | 0.53085 | 0.83332 | 1.02657 | competitor, special |
| AT/ordinary/4771048 | 65.8330 | 50.1665 | 50.7290 | 25.5625 | 28.7505 | competitor | 0.50390 | 0.56675 | 0.98891 | strong, competitor, special |
| AT/ordinary/4614655 | 66.2915 | 50.4790 | 50.5005 | 25.2920 | 28.5625 | competitor | 0.50083 | 0.56559 | 0.99957 | strong, competitor, special |
| AU/ordinary/4771048 | 346.2295 | 81.7295 | 17.3125 | 9.6455 | 8.5835 | special | 0.49580 | 0.49580 | 4.72084 | competitor, special |
| AU/ordinary/4614655 | 374.7705 | 85.0625 | 15.2705 | 9.1255 | 7.8545 | special | 0.51436 | 0.51436 | 5.57038 | competitor, special |
| AV/ordinary/4771048 | 202.3960 | 75.8955 | 73.8955 | 56.3750 | 43.6870 | special | 0.59120 | 0.59120 | 1.02707 | competitor, special |
| AV/ordinary/4614655 | 177.3750 | 76.9995 | 72.7705 | 58.3750 | 44.0620 | special | 0.60549 | 0.60549 | 1.05811 | competitor, special |
| AW/ordinary/4771048 | 151.8330 | 182.4165 | 121.0205 | 103.9790 | 27.3335 | special | 0.22586 | 0.22586 | 1.25461 | competitor, special |
| AW/ordinary/4614655 | 163.4590 | 190.2915 | 68.7710 | 61.4375 | 29.6880 | special | 0.43169 | 0.43169 | 2.37686 | competitor, special |
| AX/ordinary/4771048 | 2200.1670 | 165.4585 | 172.9790 | 151.1040 | 112.3120 | special | 0.64928 | 0.64928 | 0.95652 | strong, competitor, special |
| AX/ordinary/4614655 | 1676.9580 | 165.2915 | 179.3535 | 163.3540 | 110.0210 | special | 0.61343 | 0.61343 | 0.92160 | strong, competitor, special |
| AY/ordinary/4771048 | 148.5625 | 137.1455 | 93.2290 | 53.7915 | 40.6460 | special | 0.43598 | 0.43598 | 1.47106 | competitor, special |
| AY/ordinary/4614655 | 167.1665 | 140.1045 | 94.4375 | 50.2495 | 40.1665 | special | 0.42532 | 0.42532 | 1.48357 | competitor, special |
| AZ/ordinary/4771048 | 682.1040 | 425.1460 | 434.1455 | 425.4580 | 101.3960 | special | 0.23355 | 0.23355 | 0.97927 | strong, competitor, special |
| AZ/ordinary/4614655 | 691.0005 | 424.3545 | 426.2285 | 427.2500 | 104.7915 | special | 0.24586 | 0.24586 | 0.99560 | strong, special |
| BA/ordinary/4771048 | 283.0835 | 178.4790 | 381.6875 | 118.3540 | 46.6045 | special | 0.12210 | 0.12210 | 0.46761 | direct, strong, competitor, special |
| BA/ordinary/4614655 | 289.9795 | 186.8960 | 408.1250 | 123.1455 | 46.1250 | special | 0.11302 | 0.11302 | 0.45794 | direct, strong, competitor, special |
| BB/ordinary/4771048 | 461.3750 | 546.7500 | 290.2500 | 319.3960 | 493.6455 | competitor | 1.10042 | 1.70076 | 1.58958 | none |
| BB/ordinary/4614655 | 468.0000 | 570.1040 | 362.7080 | 557.2080 | 366.1455 | special | 1.00948 | 1.00948 | 1.29029 | none |
| BC/ordinary/4771048 | 214.7500 | 84.4375 | 69.5205 | 44.9165 | 59.3335 | competitor | 0.64609 | 0.85347 | 1.21457 | competitor, special |
| BC/ordinary/4614655 | 201.0005 | 82.9580 | 68.2080 | 43.3540 | 54.8745 | competitor | 0.63561 | 0.80452 | 1.21625 | competitor, special |
| BD/ordinary/4771048 | 87.0210 | 33.9585 | 30.5000 | 22.9585 | 22.5205 | special | 0.73838 | 0.73838 | 1.11339 | competitor, special |
| BD/ordinary/4614655 | 83.8545 | 33.3545 | 29.0415 | 21.8540 | 20.7710 | special | 0.71522 | 0.71522 | 1.14851 | competitor, special |
| BE/ordinary/4771048 | 779.3545 | 197.7915 | 100.8745 | 89.3120 | 81.2295 | special | 0.80525 | 0.80525 | 1.96077 | competitor, special |
| BE/ordinary/4614655 | 718.0205 | 134.3340 | 84.3745 | 73.0410 | 65.6045 | special | 0.77754 | 0.77754 | 1.59212 | competitor, special |
| BF/ordinary/4771048 | 34.9370 | 29.9170 | 28.0835 | 10.2085 | 11.6250 | competitor | 0.36351 | 0.41394 | 1.06529 | competitor, special |
| BF/ordinary/4614655 | 35.2290 | 38.7085 | 38.0210 | 16.3745 | 17.0620 | competitor | 0.43067 | 0.44875 | 0.92657 | direct, competitor, special |
| BG/ordinary/4771048 | 148.4790 | 164.1455 | 173.3960 | 135.9585 | 24.5620 | special | 0.14165 | 0.14165 | 0.85630 | direct, strong, competitor, special |
| BG/ordinary/4614655 | 141.1250 | 145.4585 | 154.8955 | 123.1460 | 24.8960 | special | 0.16073 | 0.16073 | 0.91110 | direct, strong, competitor, special |
| BH/ordinary/4771048 | 296.5415 | 130.1660 | 84.0630 | 52.2500 | 43.5415 | special | 0.51796 | 0.51796 | 1.54843 | competitor, special |
| BH/ordinary/4614655 | 277.1040 | 120.3750 | 83.6040 | 49.9580 | 39.0000 | special | 0.46648 | 0.46648 | 1.43982 | competitor, special |
| BI/ordinary/4771048 | 704.1040 | 250.3335 | 806.1875 | 601.1875 | 137.5000 | special | 0.17056 | 0.17056 | 0.31052 | direct, strong, competitor, special |
| BI/ordinary/4614655 | 689.3125 | 139.0625 | 778.0210 | 578.1040 | 134.2710 | special | 0.17258 | 0.17258 | 0.17874 | direct, strong, competitor, special |
| BJ/ordinary/4771048 | 230.1250 | 407.4790 | 227.5835 | 130.6875 | 67.0630 | special | 0.29467 | 0.29467 | 1.01117 | competitor, special |
| BJ/ordinary/4614655 | 251.4165 | 461.7705 | 250.6250 | 148.7500 | 80.6875 | special | 0.32195 | 0.32195 | 1.00316 | competitor, special |
| BK/ordinary/4771048 | 813.1665 | 180.8745 | 131.9380 | 55.0415 | 40.0625 | special | 0.30365 | 0.30365 | 1.37091 | competitor, special |
| BK/ordinary/4614655 | 750.2505 | 120.4375 | 107.8125 | 39.0830 | 31.0620 | special | 0.28811 | 0.28811 | 1.11710 | competitor, special |
| BL/ordinary/4771048 | 663.7710 | 555.3755 | 405.0005 | 318.3335 | 251.2080 | special | 0.62027 | 0.62027 | 1.37130 | competitor, special |
| BL/ordinary/4614655 | 609.8545 | 505.4790 | 367.0000 | 279.7710 | 209.5620 | special | 0.57101 | 0.57101 | 1.37733 | competitor, special |
| BM/ordinary/4771048 | 392.3340 | 297.9790 | 104.9170 | 68.3335 | 44.4795 | special | 0.42395 | 0.42395 | 2.84014 | competitor, special |
| BM/ordinary/4614655 | 394.7080 | 301.3125 | 178.9370 | 112.0000 | 71.8540 | special | 0.40156 | 0.40156 | 1.68390 | competitor, special |
| BN/ordinary/4771048 | 147.5620 | 147.1045 | 152.3335 | 136.4585 | 86.0210 | special | 0.56469 | 0.56469 | 0.96567 | direct, strong, competitor, special |
| BN/ordinary/4614655 | 136.5835 | 134.6455 | 143.1250 | 125.6040 | 79.8540 | special | 0.55793 | 0.55793 | 0.94075 | direct, strong, competitor, special |
| BO/ordinary/4771048 | 28.1870 | 68.3125 | 6.0625 | 18.8955 | 11.9585 | special | 1.97254 | 1.97254 | 4.64940 | none |
| BO/ordinary/4614655 | 17.8960 | 88.1465 | 11.1665 | 21.6255 | 13.5000 | special | 1.20897 | 1.20897 | 1.60265 | none |
| BP/ordinary/4771048 | 626.6880 | 75.1045 | 45.8545 | 69.7290 | 13.3750 | special | 0.29168 | 0.29168 | 1.63789 | special |
| BP/ordinary/4614655 | 641.2080 | 68.7915 | 39.0415 | 77.2710 | 12.8125 | special | 0.32818 | 0.32818 | 1.76201 | special |
| BQ/ordinary/4771048 | 381.1250 | 323.2500 | 286.3955 | 279.2290 | 34.9790 | special | 0.12214 | 0.12214 | 1.12868 | competitor, special |
| BQ/ordinary/4614655 | 370.9375 | 312.0415 | 289.0000 | 282.3540 | 32.5625 | special | 0.11267 | 0.11267 | 1.07973 | competitor, special |
| BR/ordinary/4771048 | 196.8750 | 38.5005 | 18.3540 | 14.6255 | 18.7290 | competitor | 0.79686 | 1.02043 | 2.09766 | competitor |
| BR/ordinary/4614655 | 187.9580 | 37.3335 | 17.8540 | 13.2710 | 18.8960 | competitor | 0.74331 | 1.05836 | 2.09104 | competitor |
| BS/ordinary/4771048 | 382.8960 | 226.3125 | 189.4995 | 153.6040 | 89.9370 | special | 0.47460 | 0.47460 | 1.19426 | competitor, special |
| BS/ordinary/4614655 | 388.5415 | 234.9380 | 210.7085 | 162.6465 | 86.5840 | special | 0.41092 | 0.41092 | 1.11499 | competitor, special |
| BT/ordinary/4771048 | 253.4585 | 134.6040 | 152.5415 | 69.8335 | 95.7085 | competitor | 0.45780 | 0.62743 | 0.88241 | strong, competitor, special |
| BT/ordinary/4614655 | 254.9375 | 127.9375 | 145.2290 | 69.8750 | 96.1875 | competitor | 0.48114 | 0.66232 | 0.88094 | strong, competitor, special |
| BU/ordinary/4771048 | 642.6245 | 415.3755 | 653.2705 | 259.7080 | 142.8330 | special | 0.21864 | 0.21864 | 0.63584 | direct, strong, competitor, special |
| BU/ordinary/4614655 | 656.4375 | 481.2500 | 682.0005 | 261.9170 | 155.8130 | special | 0.22846 | 0.22846 | 0.70564 | direct, strong, competitor, special |
| BV/ordinary/4771048 | 848.9380 | 140.0625 | 102.0620 | 112.0415 | 59.6255 | special | 0.58421 | 0.58421 | 1.37233 | special |
| BV/ordinary/4614655 | 975.1665 | 156.3750 | 107.7910 | 117.1040 | 58.4795 | special | 0.54253 | 0.54253 | 1.45072 | special |
| BW/ordinary/4771048 | 61.6250 | 520.9785 | 62.8540 | 146.5835 | 195.8125 | direct | 0.98045 | 3.11535 | 0.98045 | direct |
| BW/ordinary/4614655 | 81.2915 | 551.4790 | 83.9585 | 180.1875 | 186.6040 | direct | 0.96823 | 2.22257 | 0.96823 | direct |
| BX/ordinary/4771048 | 100.4165 | 47.9580 | 9.8540 | 6.1660 | 8.7500 | competitor | 0.62574 | 0.88796 | 4.86686 | competitor, special |
| BX/ordinary/4614655 | 94.8335 | 44.8960 | 9.3750 | 5.2710 | 7.3955 | competitor | 0.56224 | 0.78885 | 4.78891 | competitor, special |
| BY/ordinary/4771048 | 480.0210 | 63.9580 | 62.3330 | 66.0000 | 59.9995 | special | 0.96256 | 0.96256 | 1.02607 | special |
| BY/ordinary/4614655 | 453.4795 | 55.5835 | 58.6460 | 56.1250 | 57.2915 | strong | 0.94778 | 0.97690 | 0.94778 | strong, competitor, special |
| BZ/ordinary/4771048 | 612.1875 | 416.9795 | 163.8745 | 102.6870 | 69.3130 | special | 0.42296 | 0.42296 | 2.54451 | competitor, special |
| BZ/ordinary/4614655 | 585.7500 | 438.5835 | 160.8750 | 89.3330 | 62.0210 | special | 0.38552 | 0.38552 | 2.72624 | competitor, special |
| CA/ordinary/4771048 | 450.7705 | 178.8545 | 144.0215 | 90.1040 | 94.3545 | competitor | 0.62563 | 0.65514 | 1.24186 | competitor, special |
| CA/ordinary/4614655 | 439.2705 | 176.3955 | 129.5005 | 79.1875 | 86.5210 | competitor | 0.61148 | 0.66811 | 1.36212 | competitor, special |
| CB/ordinary/4771048 | 242.4375 | 65.9585 | 56.2920 | 40.9375 | 47.4370 | competitor | 0.72723 | 0.84270 | 1.17172 | competitor, special |
| CB/ordinary/4614655 | 239.0210 | 63.2705 | 55.0210 | 37.2710 | 42.8955 | competitor | 0.67740 | 0.77962 | 1.14993 | competitor, special |
| CC/ordinary/4771048 | 180.3960 | 38.1040 | 29.8125 | 27.7710 | 15.1665 | special | 0.50873 | 0.50873 | 1.27812 | competitor, special |
| CC/ordinary/4614655 | 200.6880 | 38.8540 | 32.5830 | 28.3960 | 14.5000 | special | 0.44502 | 0.44502 | 1.19246 | competitor, special |
| CD/ordinary/4771048 | 85.6670 | 74.1460 | 59.5005 | 61.4165 | 46.9375 | special | 0.78886 | 0.78886 | 1.24614 | special |
| CD/ordinary/4614655 | 89.0000 | 95.4380 | 61.6875 | 65.5835 | 51.5835 | special | 0.83621 | 0.83621 | 1.44276 | special |
| CE/ordinary/4771048 | 60.7290 | 81.9580 | 106.5205 | 89.8745 | 30.0835 | special | 0.28242 | 0.28242 | 0.57012 | direct, strong, competitor, special |
| CE/ordinary/4614655 | 54.8125 | 82.3540 | 101.1250 | 83.5000 | 29.4370 | special | 0.29110 | 0.29110 | 0.54203 | direct, strong, competitor, special |
| CF/ordinary/4771048 | 148.7920 | 74.6455 | 53.5420 | 40.5420 | 10.9165 | special | 0.20389 | 0.20389 | 1.39415 | competitor, special |
| CF/ordinary/4614655 | 142.3125 | 73.3125 | 53.5625 | 39.7705 | 11.1250 | special | 0.20770 | 0.20770 | 1.36873 | competitor, special |
| CG/ordinary/4771048 | 682.2710 | 483.5210 | 504.4165 | 237.9170 | 457.1665 | competitor | 0.47167 | 0.90633 | 0.95857 | strong, competitor, special |
| CG/ordinary/4614655 | 700.2915 | 502.1040 | 518.1250 | 244.0420 | 472.5625 | competitor | 0.47101 | 0.91206 | 0.96908 | strong, competitor, special |
| CH/ordinary/4771048 | 5933.0420 | 283.7085 | 250.5625 | 253.9790 | 38.0000 | special | 0.15166 | 0.15166 | 1.13229 | special |
| CH/ordinary/4614655 | 5072.9375 | 238.6875 | 208.8335 | 213.9375 | 27.4790 | special | 0.13158 | 0.13158 | 1.14296 | special |
| CI/ordinary/4771048 | 504.2505 | 79.0205 | 71.0415 | 98.1045 | 25.8960 | special | 0.36452 | 0.36452 | 1.11231 | special |
| CI/ordinary/4614655 | 535.7295 | 105.0205 | 89.6250 | 132.2915 | 36.0830 | special | 0.40260 | 0.40260 | 1.17178 | special |
| CJ/ordinary/4771048 | 154.7500 | 113.9995 | 113.9170 | 57.6250 | 38.0005 | special | 0.33358 | 0.33358 | 1.00072 | competitor, special |
| CJ/ordinary/4614655 | 140.5620 | 111.9580 | 116.6460 | 56.4585 | 38.8125 | special | 0.33274 | 0.33274 | 0.95981 | strong, competitor, special |
| CK/ordinary/4771048 | 143.8540 | 115.7085 | 128.5630 | 44.7710 | 42.9590 | special | 0.33415 | 0.33415 | 0.90001 | strong, competitor, special |
| CK/ordinary/4614655 | 142.6255 | 114.2705 | 124.8955 | 40.3125 | 40.6670 | competitor | 0.32277 | 0.32561 | 0.91493 | strong, competitor, special |
| CL/ordinary/4771048 | 245.0415 | 199.3125 | 111.1040 | 53.6875 | 54.3750 | competitor | 0.48322 | 0.48941 | 1.79393 | competitor, special |
| CL/ordinary/4614655 | 209.2290 | 166.5000 | 84.5420 | 42.8125 | 42.4585 | special | 0.50222 | 0.50222 | 1.96944 | competitor, special |
| CM/ordinary/4771048 | 170.1875 | 200.1665 | 225.8955 | 112.2285 | 110.5625 | special | 0.48944 | 0.48944 | 0.75339 | direct, strong, competitor, special |
| CM/ordinary/4614655 | 156.0420 | 191.5000 | 211.2495 | 112.7710 | 103.4995 | special | 0.48994 | 0.48994 | 0.73866 | direct, strong, competitor, special |
| CN/ordinary/4771048 | 143.6670 | 101.3545 | 86.3125 | 26.7710 | 26.2285 | special | 0.30388 | 0.30388 | 1.17427 | competitor, special |
| CN/ordinary/4614655 | 145.6875 | 112.7705 | 110.1245 | 35.9370 | 35.4580 | special | 0.32198 | 0.32198 | 1.02403 | competitor, special |
| CO/ordinary/4771048 | 110.3335 | 25.3960 | 19.7080 | 5.5000 | 4.8125 | special | 0.24419 | 0.24419 | 1.28861 | competitor, special |
| CO/ordinary/4614655 | 109.3335 | 19.2290 | 16.9165 | 4.2295 | 3.6875 | special | 0.21798 | 0.21798 | 1.13670 | competitor, special |
| CP/ordinary/4771048 | 466.6455 | 15.3960 | 28.8960 | 12.1465 | 13.7715 | competitor | 0.42035 | 0.47659 | 0.53281 | strong, competitor, special |
| CP/ordinary/4614655 | 184.5625 | 16.7710 | 23.6455 | 9.2710 | 14.9995 | competitor | 0.39208 | 0.63435 | 0.70927 | strong, competitor, special |
| CQ/ordinary/4771048 | 303.3955 | 361.7085 | 320.6460 | 59.0415 | 57.8750 | special | 0.18050 | 0.18050 | 0.94620 | direct, competitor, special |
| CQ/ordinary/4614655 | 291.0420 | 402.8960 | 329.9585 | 60.6040 | 60.4165 | special | 0.18310 | 0.18310 | 0.88206 | direct, competitor, special |
| CR/ordinary/4771048 | 110.5625 | 108.1880 | 40.8750 | 31.6880 | 20.5000 | special | 0.50153 | 0.50153 | 2.64680 | competitor, special |
| CR/ordinary/4614655 | 105.7705 | 95.5415 | 35.9585 | 24.2080 | 18.1045 | special | 0.50348 | 0.50348 | 2.65699 | competitor, special |
| CS/ordinary/4771048 | 302.1670 | 355.6665 | 343.6250 | 320.7500 | 69.5000 | special | 0.20226 | 0.20226 | 0.87935 | direct, competitor, special |
| CS/ordinary/4614655 | 286.1460 | 330.3335 | 304.2290 | 288.8745 | 68.0625 | special | 0.22372 | 0.22372 | 0.94056 | direct, competitor, special |
| CT/ordinary/4771048 | 1759.9370 | 418.8960 | 262.7915 | 497.1875 | 287.3125 | special | 1.09331 | 1.09331 | 1.59402 | none |
| CT/ordinary/4614655 | 1711.9165 | 616.5420 | 459.8955 | 459.1045 | 261.6250 | special | 0.56888 | 0.56888 | 1.34061 | competitor, special |
| CU/ordinary/4771048 | 368.4165 | 241.8120 | 133.7710 | 110.8745 | 108.6880 | special | 0.81249 | 0.81249 | 1.80766 | competitor, special |
| CU/ordinary/4614655 | 322.8330 | 201.5000 | 122.9170 | 96.5205 | 98.0625 | competitor | 0.78525 | 0.79779 | 1.63932 | competitor, special |

## Adverse traffic

Each runtime has 198 planned jobs. N counts comparable jobs for that row. Totals sum job medians in milliseconds over exactly those jobs.

| Python | Control | N | Control ms | Opt ms | GM | Min | Max | Wins | Ties | Losses | Both |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3.13 | Fastest | 198 | 27.2502 | 58.2174 | 0.38668 | 0.04995 | 1.00764 | 1 | 0 | 197 | 0/99 |
| 3.13 | All four | 198 | 27.2502 | 58.2174 | 0.38668 | 0.04995 | 1.00764 | 1 | 0 | 197 | 0/99 |
| 3.13 | Special | 198 | 33.2087 | 58.2174 | 0.46226 | 0.05531 | 2.73947 | 33 | 0 | 165 | 16/99 |
| 3.13 | Base | 198 | 44.3432 | 58.2174 | 0.71559 | 0.07591 | 16.91110 | 18 | 0 | 180 | 5/99 |
| 3.13 | Rival | 198 | 42.4717 | 58.2174 | 0.67596 | 0.04995 | 4.39532 | 53 | 0 | 145 | 24/99 |
| 3.15 | Fastest | 198 | 23.4225 | 51.8806 | 0.37879 | 0.05664 | 1.00800 | 1 | 0 | 197 | 0/99 |
| 3.15 | All four | 198 | 23.4225 | 51.8806 | 0.37879 | 0.05664 | 1.00800 | 1 | 0 | 197 | 0/99 |
| 3.15 | Special | 198 | 28.6964 | 51.8806 | 0.45131 | 0.06753 | 2.66562 | 29 | 0 | 169 | 14/99 |
| 3.15 | Base | 198 | 37.8938 | 51.8806 | 0.69494 | 0.08555 | 16.75680 | 17 | 0 | 181 | 6/99 |
| 3.15 | Rival | 198 | 36.9092 | 51.8806 | 0.64860 | 0.05664 | 5.16667 | 53 | 0 | 145 | 23/99 |

### 3.13 · adverse · microseconds per job

| Job | Direct | Strong | Opt | Rival | Special | Fastest label | Fastest/Opt | Special/Opt | Base/Opt | Faster methods |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A/adverse/4771048 | 73.0005 | 99.5005 | 93.9795 | 74.8120 | 136.8335 | direct | 0.77677 | 1.45599 | 0.77677 | direct, competitor |
| A/adverse/4614655 | 71.1670 | 94.8330 | 91.2710 | 68.6670 | 127.1875 | competitor | 0.75234 | 1.39351 | 0.77973 | direct, competitor |
| B/adverse/4771048 | 20.5210 | 36.3750 | 40.1250 | 36.0000 | 24.5830 | direct | 0.51143 | 0.61266 | 0.51143 | direct, strong, competitor, special |
| B/adverse/4614655 | 18.0835 | 33.2915 | 37.7915 | 33.9790 | 22.1875 | direct | 0.47851 | 0.58710 | 0.47851 | direct, strong, competitor, special |
| C/adverse/4771048 | 178.4790 | 187.5420 | 199.8125 | 96.9795 | 92.2080 | special | 0.46147 | 0.46147 | 0.89323 | direct, strong, competitor, special |
| C/adverse/4614655 | 192.8130 | 200.5625 | 208.1255 | 101.9790 | 96.0205 | special | 0.46136 | 0.46136 | 0.92643 | direct, strong, competitor, special |
| D/adverse/4771048 | 22.6255 | 139.4170 | 298.0420 | 28.4165 | 18.3125 | special | 0.06144 | 0.06144 | 0.07591 | direct, strong, competitor, special |
| D/adverse/4614655 | 19.5625 | 130.8750 | 196.2295 | 25.8125 | 17.0415 | special | 0.08684 | 0.08684 | 0.09969 | direct, strong, competitor, special |
| E/adverse/4771048 | 47.7495 | 80.9375 | 88.1460 | 76.4170 | 41.9170 | special | 0.47554 | 0.47554 | 0.54171 | direct, strong, competitor, special |
| E/adverse/4614655 | 41.2710 | 68.9590 | 74.5620 | 63.9375 | 36.7710 | special | 0.49316 | 0.49316 | 0.55351 | direct, strong, competitor, special |
| F/adverse/4771048 | 277.0620 | 94.8330 | 124.2920 | 83.1040 | 324.5000 | competitor | 0.66862 | 2.61079 | 0.76299 | strong, competitor |
| F/adverse/4614655 | 372.7715 | 95.7705 | 137.1455 | 95.2500 | 317.9790 | competitor | 0.69452 | 2.31855 | 0.69831 | strong, competitor |
| G/adverse/4771048 | 30.1250 | 90.8540 | 80.7710 | 111.3335 | 25.2915 | special | 0.31313 | 0.31313 | 0.37297 | direct, special |
| G/adverse/4614655 | 32.6460 | 110.1455 | 96.8745 | 132.0000 | 28.7295 | special | 0.29656 | 0.29656 | 0.33699 | direct, special |
| H/adverse/4771048 | 839.2710 | 312.3130 | 317.6665 | 220.5625 | 314.5620 | competitor | 0.69432 | 0.99023 | 0.98315 | strong, competitor, special |
| H/adverse/4614655 | 716.5625 | 281.5625 | 287.7295 | 198.8750 | 277.4585 | competitor | 0.69119 | 0.96430 | 0.97857 | strong, competitor, special |
| I/adverse/4771048 | 261.8120 | 28.2705 | 28.3125 | 28.6665 | 11.6460 | special | 0.41134 | 0.41134 | 0.99852 | strong, special |
| I/adverse/4614655 | 248.3125 | 27.7290 | 27.7710 | 28.3960 | 11.3545 | special | 0.40886 | 0.40886 | 0.99849 | strong, special |
| J/adverse/4771048 | 429.1455 | 542.2505 | 230.3330 | 194.0210 | 459.2710 | competitor | 0.84235 | 1.99394 | 1.86315 | competitor |
| J/adverse/4614655 | 412.4795 | 511.9170 | 221.7500 | 194.3125 | 445.7080 | competitor | 0.87627 | 2.00996 | 1.86011 | competitor |
| K/adverse/4771048 | 1071.3540 | 1351.6460 | 1374.7295 | 1062.4995 | 969.5000 | special | 0.70523 | 0.70523 | 0.77932 | direct, strong, competitor, special |
| K/adverse/4614655 | 1096.2085 | 1332.1880 | 1372.9790 | 1052.3330 | 980.9170 | special | 0.71444 | 0.71444 | 0.79842 | direct, strong, competitor, special |
| L/adverse/4771048 | 72.9375 | 109.4795 | 108.2080 | 72.0415 | 40.4165 | special | 0.37351 | 0.37351 | 0.67405 | direct, competitor, special |
| L/adverse/4614655 | 76.0840 | 105.9375 | 114.3120 | 74.7705 | 35.4375 | special | 0.31001 | 0.31001 | 0.66558 | direct, strong, competitor, special |
| M/adverse/4771048 | 750.2080 | 447.2500 | 27.5415 | 23.9370 | 5.9580 | special | 0.21633 | 0.21633 | 16.23913 | competitor, special |
| M/adverse/4614655 | 745.1665 | 439.3335 | 25.9790 | 23.1045 | 5.7500 | special | 0.22133 | 0.22133 | 16.91110 | competitor, special |
| N/adverse/4771048 | 72.7505 | 81.2495 | 82.4165 | 50.5830 | 22.4795 | special | 0.27275 | 0.27275 | 0.88272 | direct, strong, competitor, special |
| N/adverse/4614655 | 75.4790 | 83.0000 | 82.8960 | 52.8750 | 24.4375 | special | 0.29480 | 0.29480 | 0.91053 | direct, competitor, special |
| O/adverse/4771048 | 24.0210 | 144.4375 | 142.1040 | 13.8335 | 15.5205 | competitor | 0.09735 | 0.10922 | 0.16904 | direct, competitor, special |
| O/adverse/4614655 | 27.5625 | 140.5005 | 141.1245 | 13.8750 | 16.2705 | competitor | 0.09832 | 0.11529 | 0.19531 | direct, strong, competitor, special |
| P/adverse/4771048 | 292.7080 | 163.8335 | 167.5420 | 589.3750 | 116.8755 | special | 0.69759 | 0.69759 | 0.97787 | strong, special |
| P/adverse/4614655 | 297.6045 | 158.5000 | 159.1875 | 637.4165 | 118.4165 | special | 0.74388 | 0.74388 | 0.99568 | strong, special |
| Q/adverse/4771048 | 17.2295 | 39.9795 | 19.5205 | 23.4785 | 45.0000 | direct | 0.88264 | 2.30527 | 0.88264 | direct |
| Q/adverse/4614655 | 18.3955 | 41.5625 | 20.8750 | 25.0210 | 49.2500 | direct | 0.88122 | 2.35928 | 0.88122 | direct |
| R/adverse/4771048 | 15.5205 | 25.1465 | 30.4580 | 7.5415 | 10.6670 | competitor | 0.24760 | 0.35022 | 0.50957 | direct, strong, competitor, special |
| R/adverse/4614655 | 16.8540 | 26.6045 | 32.7920 | 8.3535 | 11.1040 | competitor | 0.25474 | 0.33862 | 0.51397 | direct, strong, competitor, special |
| S/adverse/4771048 | 57.2920 | 123.2290 | 559.4790 | 62.7920 | 191.7290 | direct | 0.10240 | 0.34269 | 0.10240 | direct, strong, competitor, special |
| S/adverse/4614655 | 62.6040 | 84.9585 | 592.8125 | 72.4375 | 197.8335 | direct | 0.10561 | 0.33372 | 0.10561 | direct, strong, competitor, special |
| T/adverse/4771048 | 1631.3750 | 386.4795 | 395.0830 | 615.1455 | 136.0420 | special | 0.34434 | 0.34434 | 0.97822 | strong, special |
| T/adverse/4614655 | 1508.0210 | 310.4375 | 317.6045 | 542.8335 | 126.9790 | special | 0.39980 | 0.39980 | 0.97743 | strong, special |
| U/adverse/4771048 | 713.4165 | 545.1035 | 802.3755 | 198.2500 | 194.5630 | special | 0.24248 | 0.24248 | 0.67936 | direct, strong, competitor, special |
| U/adverse/4614655 | 632.8960 | 269.3955 | 391.4995 | 158.7500 | 156.7080 | special | 0.40028 | 0.40028 | 0.68811 | strong, competitor, special |
| V/adverse/4771048 | 531.2495 | 686.3750 | 570.3545 | 45.7715 | 48.0000 | competitor | 0.08025 | 0.08416 | 0.93144 | direct, competitor, special |
| V/adverse/4614655 | 522.1875 | 682.7085 | 579.8750 | 44.5205 | 46.7920 | competitor | 0.07678 | 0.08069 | 0.90052 | direct, competitor, special |
| W/adverse/4771048 | 257.4795 | 454.2500 | 629.9160 | 339.7495 | 688.6460 | direct | 0.40875 | 1.09323 | 0.40875 | direct, strong, competitor |
| W/adverse/4614655 | 249.4165 | 419.0625 | 537.3125 | 310.8750 | 630.9790 | direct | 0.46419 | 1.17432 | 0.46419 | direct, strong, competitor |
| X/adverse/4771048 | 244.3750 | 155.9585 | 186.4995 | 266.1665 | 164.1875 | strong | 0.83624 | 0.88036 | 0.83624 | strong, special |
| X/adverse/4614655 | 243.1665 | 169.6040 | 203.6665 | 276.0625 | 158.9375 | special | 0.78038 | 0.78038 | 0.83275 | strong, special |
| Y/adverse/4771048 | 915.0420 | 1272.6245 | 1211.2915 | 960.5835 | 949.0415 | direct | 0.75543 | 0.78350 | 0.75543 | direct, competitor, special |
| Y/adverse/4614655 | 760.1460 | 1053.7705 | 1070.0005 | 876.4795 | 730.2500 | special | 0.68248 | 0.68248 | 0.71042 | direct, strong, competitor, special |
| Z/adverse/4771048 | 48.7705 | 53.7085 | 60.1255 | 49.5205 | 38.0205 | special | 0.63235 | 0.63235 | 0.81115 | direct, strong, competitor, special |
| Z/adverse/4614655 | 54.0830 | 55.0420 | 66.9790 | 53.5830 | 40.7290 | special | 0.60809 | 0.60809 | 0.80746 | direct, strong, competitor, special |
| AA/adverse/4771048 | 255.1040 | 294.6045 | 265.1870 | 266.8330 | 250.5840 | special | 0.94493 | 0.94493 | 0.96198 | direct, special |
| AA/adverse/4614655 | 255.7915 | 291.9995 | 263.6665 | 263.5630 | 246.2915 | special | 0.93410 | 0.93410 | 0.97013 | direct, competitor, special |
| AB/adverse/4771048 | 564.7710 | 583.9790 | 704.8330 | 587.8540 | 386.2710 | special | 0.54803 | 0.54803 | 0.80128 | direct, strong, competitor, special |
| AB/adverse/4614655 | 446.3960 | 512.0000 | 560.5620 | 506.0000 | 325.5625 | special | 0.58078 | 0.58078 | 0.79634 | direct, strong, competitor, special |
| AC/adverse/4771048 | 9.5000 | 12.1250 | 21.3335 | 21.8330 | 11.0830 | direct | 0.44531 | 0.51951 | 0.44531 | direct, strong, special |
| AC/adverse/4614655 | 9.2295 | 11.8130 | 21.3335 | 21.8125 | 10.8330 | direct | 0.43263 | 0.50779 | 0.43263 | direct, strong, special |
| AD/adverse/4771048 | 372.4170 | 183.2085 | 213.5625 | 190.7915 | 14.0420 | special | 0.06575 | 0.06575 | 0.85787 | strong, competitor, special |
| AD/adverse/4614655 | 453.9790 | 171.2915 | 205.1040 | 177.9375 | 14.6880 | special | 0.07161 | 0.07161 | 0.83514 | strong, competitor, special |
| AE/adverse/4771048 | 134.8540 | 162.8955 | 233.8545 | 176.8330 | 32.8125 | special | 0.14031 | 0.14031 | 0.57666 | direct, strong, competitor, special |
| AE/adverse/4614655 | 138.6250 | 169.2920 | 246.0830 | 178.6880 | 31.9375 | special | 0.12978 | 0.12978 | 0.56333 | direct, strong, competitor, special |
| AF/adverse/4771048 | 8.5000 | 9.0415 | 6.8745 | 7.6045 | 3.3745 | special | 0.49087 | 0.49087 | 1.23645 | special |
| AF/adverse/4614655 | 11.5415 | 12.1045 | 9.0205 | 10.3125 | 4.2295 | special | 0.46888 | 0.46888 | 1.27947 | special |
| AG/adverse/4771048 | 641.6875 | 1039.2495 | 1256.2710 | 900.1665 | 470.3545 | special | 0.37441 | 0.37441 | 0.51079 | direct, strong, competitor, special |
| AG/adverse/4614655 | 687.2500 | 1143.3125 | 1382.6875 | 994.5830 | 514.5210 | special | 0.37212 | 0.37212 | 0.49704 | direct, strong, competitor, special |
| AH/adverse/4771048 | 1434.7705 | 1046.4790 | 2011.3330 | 267.8960 | 237.6870 | special | 0.11817 | 0.11817 | 0.52029 | direct, strong, competitor, special |
| AH/adverse/4614655 | 1380.8750 | 938.5415 | 1839.1245 | 254.2710 | 218.4585 | special | 0.11878 | 0.11878 | 0.51032 | direct, strong, competitor, special |
| AI/adverse/4771048 | 222.8960 | 230.8130 | 278.8125 | 249.2495 | 232.5840 | direct | 0.79945 | 0.83420 | 0.79945 | direct, strong, competitor, special |
| AI/adverse/4614655 | 228.7500 | 235.0210 | 321.9795 | 251.5415 | 239.4580 | direct | 0.71045 | 0.74371 | 0.71045 | direct, strong, competitor, special |
| AJ/adverse/4771048 | 344.4795 | 393.3540 | 363.2505 | 321.9995 | 329.4170 | competitor | 0.88644 | 0.90686 | 0.94832 | direct, competitor, special |
| AJ/adverse/4614655 | 358.5630 | 405.5415 | 374.7290 | 333.0000 | 339.5625 | competitor | 0.88864 | 0.90615 | 0.95686 | direct, competitor, special |
| AK/adverse/4771048 | 63.7085 | 81.2290 | 144.1460 | 97.7915 | 71.9585 | direct | 0.44197 | 0.49921 | 0.44197 | direct, strong, competitor, special |
| AK/adverse/4614655 | 56.6455 | 70.8750 | 121.3750 | 86.0210 | 64.9795 | direct | 0.46670 | 0.53536 | 0.46670 | direct, strong, competitor, special |
| AL/adverse/4771048 | 63.0210 | 35.7915 | 44.8540 | 37.8545 | 22.3540 | special | 0.49837 | 0.49837 | 0.79796 | strong, competitor, special |
| AL/adverse/4614655 | 53.7710 | 30.0210 | 45.7290 | 40.9795 | 22.7915 | special | 0.49840 | 0.49840 | 0.65650 | strong, competitor, special |
| AM/adverse/4771048 | 124.5830 | 159.2290 | 163.6460 | 89.1870 | 32.0620 | special | 0.19592 | 0.19592 | 0.76130 | direct, strong, competitor, special |
| AM/adverse/4614655 | 124.5630 | 144.5830 | 158.7290 | 89.6460 | 32.7295 | special | 0.20620 | 0.20620 | 0.78475 | direct, strong, competitor, special |
| AN/adverse/4771048 | 172.8750 | 183.0630 | 189.8125 | 158.9585 | 159.9375 | competitor | 0.83745 | 0.84261 | 0.91077 | direct, strong, competitor, special |
| AN/adverse/4614655 | 171.6870 | 175.8130 | 188.5625 | 155.0840 | 154.0835 | special | 0.81715 | 0.81715 | 0.91050 | direct, strong, competitor, special |
| AO/adverse/4771048 | 22.0835 | 24.1250 | 27.7290 | 4.9580 | 4.8125 | special | 0.17355 | 0.17355 | 0.79640 | direct, strong, competitor, special |
| AO/adverse/4614655 | 26.2080 | 25.4370 | 28.7920 | 5.2705 | 5.1875 | special | 0.18017 | 0.18017 | 0.88347 | direct, strong, competitor, special |
| AP/adverse/4771048 | 438.9165 | 376.6875 | 450.1875 | 273.2295 | 63.1665 | special | 0.14031 | 0.14031 | 0.83673 | direct, strong, competitor, special |
| AP/adverse/4614655 | 455.3130 | 396.4585 | 477.1250 | 300.2085 | 79.9580 | special | 0.16758 | 0.16758 | 0.83093 | direct, strong, competitor, special |
| AQ/adverse/4771048 | 453.0830 | 79.6460 | 317.1040 | 115.7085 | 34.9170 | special | 0.11011 | 0.11011 | 0.25117 | strong, competitor, special |
| AQ/adverse/4614655 | 630.8750 | 119.5205 | 570.7080 | 202.4580 | 39.5210 | special | 0.06925 | 0.06925 | 0.20942 | strong, competitor, special |
| AR/adverse/4771048 | 1769.7915 | 1930.2500 | 1974.1455 | 2102.2915 | 1783.6875 | direct | 0.89648 | 0.90352 | 0.89648 | direct, strong, special |
| AR/adverse/4614655 | 3107.9795 | 3010.4790 | 2757.6455 | 2928.9790 | 2717.5625 | special | 0.98546 | 0.98546 | 1.09168 | special |
| AS/adverse/4771048 | 29.4585 | 81.7915 | 61.7920 | 47.6665 | 27.1670 | special | 0.43965 | 0.43965 | 0.47674 | direct, competitor, special |
| AS/adverse/4614655 | 30.3545 | 92.4585 | 62.6875 | 48.9585 | 27.6040 | special | 0.44034 | 0.44034 | 0.48422 | direct, competitor, special |
| AT/adverse/4771048 | 138.2915 | 185.6250 | 195.2500 | 205.3330 | 185.3960 | direct | 0.70828 | 0.94953 | 0.70828 | direct, strong, special |
| AT/adverse/4614655 | 127.1455 | 176.8955 | 192.1045 | 202.2705 | 180.5830 | direct | 0.66186 | 0.94002 | 0.66186 | direct, strong, special |
| AU/adverse/4771048 | 64.3750 | 89.6460 | 87.6250 | 58.3545 | 45.2495 | special | 0.51640 | 0.51640 | 0.73466 | direct, competitor, special |
| AU/adverse/4614655 | 70.0420 | 98.8125 | 85.6040 | 61.1880 | 48.1460 | special | 0.56243 | 0.56243 | 0.81821 | direct, competitor, special |
| AV/adverse/4771048 | 278.6875 | 247.5210 | 258.4585 | 441.6040 | 87.1665 | special | 0.33726 | 0.33726 | 0.95768 | strong, special |
| AV/adverse/4614655 | 274.2710 | 227.3540 | 241.3125 | 560.8955 | 79.4795 | special | 0.32936 | 0.32936 | 0.94216 | strong, special |
| AW/adverse/4771048 | 233.9585 | 264.0005 | 242.4170 | 229.5210 | 230.8540 | competitor | 0.94680 | 0.95230 | 0.96511 | direct, competitor, special |
| AW/adverse/4614655 | 192.7295 | 209.6870 | 210.0210 | 174.6045 | 191.4375 | competitor | 0.83137 | 0.91152 | 0.91767 | direct, strong, competitor, special |
| AX/adverse/4771048 | 187.0415 | 210.0835 | 232.5415 | 190.7085 | 157.1665 | special | 0.67586 | 0.67586 | 0.80434 | direct, strong, competitor, special |
| AX/adverse/4614655 | 101.9580 | 99.5205 | 114.9795 | 91.9580 | 101.0620 | competitor | 0.79978 | 0.87896 | 0.86555 | direct, strong, competitor, special |
| AY/adverse/4771048 | 61.4790 | 66.6670 | 66.4370 | 49.8330 | 51.5205 | competitor | 0.75008 | 0.77548 | 0.92537 | direct, competitor, special |
| AY/adverse/4614655 | 54.9590 | 65.4165 | 66.7710 | 47.3960 | 36.3960 | special | 0.54509 | 0.54509 | 0.82310 | direct, strong, competitor, special |
| AZ/adverse/4771048 | 124.5415 | 141.2920 | 172.2290 | 173.7290 | 52.6040 | special | 0.30543 | 0.30543 | 0.72312 | direct, strong, special |
| AZ/adverse/4614655 | 148.0210 | 165.3125 | 212.7085 | 206.6460 | 58.4790 | special | 0.27493 | 0.27493 | 0.69589 | direct, strong, competitor, special |
| BA/adverse/4771048 | 17.5625 | 20.0420 | 39.6040 | 20.7295 | 11.8540 | special | 0.29931 | 0.29931 | 0.44345 | direct, strong, competitor, special |
| BA/adverse/4614655 | 9.6040 | 10.3545 | 22.1455 | 11.5415 | 7.5210 | special | 0.33962 | 0.33962 | 0.43368 | direct, strong, competitor, special |
| BB/adverse/4771048 | 543.8750 | 434.0415 | 420.5420 | 364.9790 | 481.1250 | competitor | 0.86788 | 1.14406 | 1.03210 | competitor |
| BB/adverse/4614655 | 665.2915 | 546.8120 | 576.4585 | 822.8955 | 683.3540 | strong | 0.94857 | 1.18543 | 0.94857 | strong |
| BC/adverse/4771048 | 114.5625 | 254.8545 | 290.1455 | 211.7500 | 162.5205 | direct | 0.39485 | 0.56013 | 0.39485 | direct, strong, competitor, special |
| BC/adverse/4614655 | 122.6250 | 271.5000 | 305.3120 | 242.3750 | 177.0415 | direct | 0.40164 | 0.57987 | 0.40164 | direct, strong, competitor, special |
| BD/adverse/4771048 | 77.9165 | 65.2080 | 111.5000 | 105.8125 | 27.1250 | special | 0.24327 | 0.24327 | 0.58483 | direct, strong, competitor, special |
| BD/adverse/4614655 | 72.9585 | 62.9375 | 94.8750 | 90.3125 | 24.1040 | special | 0.25406 | 0.25406 | 0.66337 | direct, strong, competitor, special |
| BE/adverse/4771048 | 519.2295 | 813.2915 | 761.5625 | 587.2910 | 329.6455 | special | 0.43285 | 0.43285 | 0.68179 | direct, competitor, special |
| BE/adverse/4614655 | 568.8125 | 867.3330 | 849.3755 | 654.5420 | 367.6665 | special | 0.43287 | 0.43287 | 0.66968 | direct, competitor, special |
| BF/adverse/4771048 | 88.8335 | 97.8955 | 99.1670 | 49.5005 | 48.3750 | special | 0.48781 | 0.48781 | 0.89580 | direct, strong, competitor, special |
| BF/adverse/4614655 | 69.1665 | 82.3335 | 80.5210 | 39.2080 | 37.8755 | special | 0.47038 | 0.47038 | 0.85899 | direct, competitor, special |
| BG/adverse/4771048 | 173.3545 | 188.6665 | 186.7500 | 178.2295 | 253.6255 | direct | 0.92827 | 1.35810 | 0.92827 | direct, competitor |
| BG/adverse/4614655 | 173.4375 | 190.6245 | 198.0420 | 174.1665 | 243.3125 | direct | 0.87576 | 1.22859 | 0.87576 | direct, strong, competitor |
| BH/adverse/4771048 | 288.3125 | 77.1875 | 94.5630 | 201.0625 | 31.5415 | special | 0.33355 | 0.33355 | 0.81625 | strong, special |
| BH/adverse/4614655 | 278.8745 | 76.0830 | 93.1455 | 181.8125 | 29.4795 | special | 0.31649 | 0.31649 | 0.81682 | strong, special |
| BI/adverse/4771048 | 112.0630 | 255.3960 | 153.2080 | 137.1455 | 182.6670 | direct | 0.73144 | 1.19228 | 0.73144 | direct, competitor |
| BI/adverse/4614655 | 122.8540 | 351.9170 | 176.9580 | 151.5420 | 189.5415 | direct | 0.69426 | 1.07111 | 0.69426 | direct, competitor |
| BJ/adverse/4771048 | 50.7705 | 122.3540 | 175.5620 | 57.7705 | 64.1670 | direct | 0.28919 | 0.36549 | 0.28919 | direct, strong, competitor, special |
| BJ/adverse/4614655 | 47.6040 | 117.2915 | 176.0830 | 51.3545 | 61.1460 | direct | 0.27035 | 0.34726 | 0.27035 | direct, strong, competitor, special |
| BK/adverse/4771048 | 443.0415 | 364.0210 | 381.2080 | 29.3540 | 21.0835 | special | 0.05531 | 0.05531 | 0.95491 | strong, competitor, special |
| BK/adverse/4614655 | 561.9165 | 500.5835 | 500.5210 | 42.1670 | 48.0415 | competitor | 0.08425 | 0.09598 | 1.00012 | competitor, special |
| BL/adverse/4771048 | 510.8745 | 444.4790 | 482.9165 | 353.1665 | 1038.7495 | competitor | 0.73132 | 2.15099 | 0.92041 | strong, competitor |
| BL/adverse/4614655 | 511.3750 | 449.2500 | 482.0415 | 368.6665 | 1043.3120 | competitor | 0.76480 | 2.16436 | 0.93197 | strong, competitor |
| BM/adverse/4771048 | 430.6040 | 350.2080 | 418.9790 | 427.9380 | 119.0625 | special | 0.28417 | 0.28417 | 0.83586 | strong, special |
| BM/adverse/4614655 | 403.7915 | 335.4165 | 393.8540 | 414.7085 | 170.6665 | special | 0.43332 | 0.43332 | 0.85163 | strong, special |
| BN/adverse/4771048 | 159.7285 | 172.5000 | 180.6040 | 107.8545 | 169.8540 | competitor | 0.59719 | 0.94048 | 0.88441 | direct, strong, competitor, special |
| BN/adverse/4614655 | 153.3540 | 168.9165 | 177.1040 | 105.6455 | 166.7290 | competitor | 0.59652 | 0.94142 | 0.86590 | direct, strong, competitor, special |
| BO/adverse/4771048 | 15.2915 | 58.3335 | 18.0210 | 79.2080 | 37.9375 | direct | 0.84854 | 2.10518 | 0.84854 | direct |
| BO/adverse/4614655 | 15.7085 | 62.1460 | 18.5210 | 78.7915 | 37.8335 | direct | 0.84815 | 2.04274 | 0.84815 | direct |
| BP/adverse/4771048 | 64.0205 | 35.6870 | 36.7085 | 37.8330 | 10.3750 | special | 0.28263 | 0.28263 | 0.97217 | strong, special |
| BP/adverse/4614655 | 65.5205 | 37.2290 | 37.2085 | 38.9170 | 10.5000 | special | 0.28219 | 0.28219 | 1.00055 | special |
| BQ/adverse/4771048 | 579.1040 | 325.4170 | 339.0830 | 340.8540 | 362.3545 | strong | 0.95970 | 1.06863 | 0.95970 | strong |
| BQ/adverse/4614655 | 582.3540 | 330.8540 | 337.4585 | 343.4165 | 363.8125 | strong | 0.98043 | 1.07810 | 0.98043 | strong |
| BR/adverse/4771048 | 568.6665 | 302.0210 | 296.8125 | 87.0000 | 61.1670 | special | 0.20608 | 0.20608 | 1.01755 | competitor, special |
| BR/adverse/4614655 | 552.3540 | 308.0210 | 291.1255 | 84.8750 | 58.6045 | special | 0.20130 | 0.20130 | 1.05804 | competitor, special |
| BS/adverse/4771048 | 1908.1460 | 1517.7915 | 1298.6250 | 572.3125 | 100.6670 | special | 0.07752 | 0.07752 | 1.16877 | competitor, special |
| BS/adverse/4614655 | 1263.1880 | 1240.0835 | 1014.8745 | 513.1040 | 89.9165 | special | 0.08860 | 0.08860 | 1.22191 | competitor, special |
| BT/adverse/4771048 | 38.0835 | 107.3750 | 232.0000 | 107.7505 | 76.9995 | direct | 0.16415 | 0.33189 | 0.16415 | direct, strong, competitor, special |
| BT/adverse/4614655 | 35.1875 | 101.4375 | 225.2705 | 115.1250 | 71.1040 | direct | 0.15620 | 0.31564 | 0.15620 | direct, strong, competitor, special |
| BU/adverse/4771048 | 230.4790 | 230.0000 | 240.7920 | 270.3955 | 133.0000 | special | 0.55234 | 0.55234 | 0.95518 | direct, strong, special |
| BU/adverse/4614655 | 218.7915 | 226.8750 | 236.3750 | 264.8960 | 129.2915 | special | 0.54698 | 0.54698 | 0.92561 | direct, strong, special |
| BV/adverse/4771048 | 35.5205 | 32.9165 | 32.4795 | 29.8755 | 21.9170 | special | 0.67479 | 0.67479 | 1.01345 | competitor, special |
| BV/adverse/4614655 | 37.5630 | 31.5625 | 31.6040 | 30.0000 | 22.7705 | special | 0.72049 | 0.72049 | 0.99869 | strong, competitor, special |
| BW/adverse/4771048 | 223.9795 | 693.6875 | 657.0835 | 237.3750 | 342.9580 | direct | 0.34087 | 0.52194 | 0.34087 | direct, competitor, special |
| BW/adverse/4614655 | 223.1670 | 658.3335 | 640.4375 | 231.4165 | 339.8545 | direct | 0.34846 | 0.53066 | 0.34846 | direct, competitor, special |
| BX/adverse/4771048 | 132.4375 | 24.5625 | 27.4795 | 19.0835 | 17.9790 | special | 0.65427 | 0.65427 | 0.89385 | strong, competitor, special |
| BX/adverse/4614655 | 129.3750 | 24.3125 | 27.1665 | 19.3545 | 18.1460 | special | 0.66796 | 0.66796 | 0.89494 | strong, competitor, special |
| BY/adverse/4771048 | 89.3750 | 30.9165 | 34.0625 | 37.1045 | 60.7290 | strong | 0.90764 | 1.78287 | 0.90764 | strong |
| BY/adverse/4614655 | 87.6665 | 34.0210 | 38.5830 | 39.2915 | 67.7910 | strong | 0.88176 | 1.75702 | 0.88176 | strong |
| BZ/adverse/4771048 | 255.2710 | 853.8960 | 1110.9585 | 415.2500 | 143.9995 | special | 0.12962 | 0.12962 | 0.22978 | direct, strong, competitor, special |
| BZ/adverse/4614655 | 244.4375 | 838.8545 | 1136.1460 | 322.6875 | 139.5830 | special | 0.12286 | 0.12286 | 0.21515 | direct, strong, competitor, special |
| CA/adverse/4771048 | 25.3960 | 25.5830 | 32.6250 | 31.4375 | 29.6875 | direct | 0.77842 | 0.90996 | 0.77842 | direct, strong, competitor, special |
| CA/adverse/4614655 | 29.7705 | 26.8960 | 35.1460 | 34.8540 | 35.5830 | strong | 0.76526 | 1.01243 | 0.76526 | direct, strong, competitor |
| CB/adverse/4771048 | 262.6455 | 121.2705 | 142.6460 | 7.1245 | 9.1455 | competitor | 0.04995 | 0.06411 | 0.85015 | strong, competitor, special |
| CB/adverse/4614655 | 275.6665 | 122.6040 | 143.0420 | 8.0630 | 24.0830 | competitor | 0.05637 | 0.16836 | 0.85712 | strong, competitor, special |
| CC/adverse/4771048 | 49.1460 | 19.8750 | 36.1045 | 35.6870 | 33.5835 | strong | 0.55049 | 0.93017 | 0.55049 | strong, competitor, special |
| CC/adverse/4614655 | 32.8125 | 19.2915 | 36.3755 | 35.8745 | 33.5420 | strong | 0.53034 | 0.92210 | 0.53034 | direct, strong, competitor, special |
| CD/adverse/4771048 | 66.0830 | 78.4580 | 79.5625 | 95.2080 | 65.5415 | special | 0.82377 | 0.82377 | 0.83058 | direct, strong, special |
| CD/adverse/4614655 | 63.2080 | 74.2710 | 77.3545 | 92.0415 | 63.9790 | direct | 0.81712 | 0.82709 | 0.81712 | direct, strong, special |
| CE/adverse/4771048 | 81.6870 | 53.9375 | 100.4585 | 69.7495 | 18.5630 | special | 0.18478 | 0.18478 | 0.53691 | direct, strong, competitor, special |
| CE/adverse/4614655 | 66.7290 | 55.9795 | 119.7500 | 71.8125 | 16.9585 | special | 0.14162 | 0.14162 | 0.46747 | direct, strong, competitor, special |
| CF/adverse/4771048 | 20.2080 | 17.9165 | 19.7500 | 20.2910 | 54.1045 | strong | 0.90716 | 2.73947 | 0.90716 | strong |
| CF/adverse/4614655 | 19.7080 | 17.1665 | 23.9790 | 20.6670 | 54.1670 | strong | 0.71590 | 2.25893 | 0.71590 | direct, strong, competitor |
| CG/adverse/4771048 | 130.5005 | 125.5000 | 125.2915 | 36.3535 | 19.1670 | special | 0.15298 | 0.15298 | 1.00166 | competitor, special |
| CG/adverse/4614655 | 131.2505 | 123.4165 | 123.7290 | 35.4790 | 17.7505 | special | 0.14346 | 0.14346 | 0.99747 | strong, competitor, special |
| CH/adverse/4771048 | 554.2500 | 30.8335 | 43.4585 | 38.7500 | 12.1040 | special | 0.27852 | 0.27852 | 0.70949 | strong, competitor, special |
| CH/adverse/4614655 | 588.2705 | 31.1875 | 43.5000 | 39.1460 | 11.9790 | special | 0.27538 | 0.27538 | 0.71695 | strong, competitor, special |
| CI/adverse/4771048 | 451.1045 | 617.3130 | 467.1045 | 619.0000 | 76.1875 | special | 0.16311 | 0.16311 | 0.96575 | direct, special |
| CI/adverse/4614655 | 483.1875 | 642.4170 | 489.0420 | 649.5830 | 89.2085 | special | 0.18241 | 0.18241 | 0.98803 | direct, special |
| CJ/adverse/4771048 | 283.5625 | 133.4375 | 143.8125 | 55.6250 | 38.3330 | special | 0.26655 | 0.26655 | 0.92786 | strong, competitor, special |
| CJ/adverse/4614655 | 284.9795 | 127.1255 | 138.7500 | 54.9160 | 40.7080 | special | 0.29339 | 0.29339 | 0.91622 | strong, competitor, special |
| CK/adverse/4771048 | 159.5625 | 147.8960 | 157.1665 | 260.9790 | 84.2710 | special | 0.53619 | 0.53619 | 0.94101 | strong, special |
| CK/adverse/4614655 | 124.6250 | 114.3130 | 124.0205 | 247.3755 | 74.8750 | special | 0.60373 | 0.60373 | 0.92173 | strong, special |
| CL/adverse/4771048 | 322.9585 | 245.5835 | 251.9795 | 179.7915 | 306.0410 | competitor | 0.71352 | 1.21455 | 0.97462 | strong, competitor |
| CL/adverse/4614655 | 331.4995 | 245.2710 | 263.7920 | 188.9370 | 318.4795 | competitor | 0.71623 | 1.20731 | 0.92979 | strong, competitor |
| CM/adverse/4771048 | 157.9580 | 181.1250 | 162.7910 | 75.3960 | 97.4995 | competitor | 0.46315 | 0.59892 | 0.97031 | direct, competitor, special |
| CM/adverse/4614655 | 170.7290 | 195.0000 | 176.5625 | 80.7910 | 103.7085 | competitor | 0.45758 | 0.58738 | 0.96696 | direct, competitor, special |
| CN/adverse/4771048 | 56.7920 | 62.0210 | 68.8335 | 35.6880 | 37.8335 | competitor | 0.51847 | 0.54964 | 0.82506 | direct, strong, competitor, special |
| CN/adverse/4614655 | 49.6460 | 67.7500 | 90.0415 | 27.9375 | 29.5620 | competitor | 0.31027 | 0.32832 | 0.55137 | direct, strong, competitor, special |
| CO/adverse/4771048 | 170.8335 | 58.6245 | 63.0000 | 177.1665 | 70.2915 | strong | 0.93055 | 1.11574 | 0.93055 | strong |
| CO/adverse/4614655 | 143.6250 | 50.8330 | 56.0835 | 151.9370 | 62.2495 | strong | 0.90638 | 1.10994 | 0.90638 | strong |
| CP/adverse/4771048 | 170.1460 | 6.2080 | 28.7295 | 8.3545 | 6.5005 | strong | 0.21608 | 0.22627 | 0.21608 | strong, competitor, special |
| CP/adverse/4614655 | 166.2505 | 7.4585 | 28.7920 | 10.5210 | 7.8750 | strong | 0.25905 | 0.27351 | 0.25905 | strong, competitor, special |
| CQ/adverse/4771048 | 166.2920 | 221.7710 | 185.7495 | 38.7500 | 37.7080 | special | 0.20300 | 0.20300 | 0.89525 | direct, competitor, special |
| CQ/adverse/4614655 | 168.5415 | 221.1875 | 185.5630 | 38.8750 | 37.4580 | special | 0.20186 | 0.20186 | 0.90827 | direct, competitor, special |
| CR/adverse/4771048 | 98.6250 | 86.1875 | 86.5415 | 104.5835 | 49.4170 | special | 0.57102 | 0.57102 | 0.99591 | strong, special |
| CR/adverse/4614655 | 105.2915 | 91.4580 | 89.8955 | 106.6670 | 51.7915 | special | 0.57613 | 0.57613 | 1.01738 | special |
| CS/adverse/4771048 | 205.8125 | 229.0620 | 233.1250 | 225.9170 | 100.5630 | special | 0.43137 | 0.43137 | 0.88284 | direct, strong, competitor, special |
| CS/adverse/4614655 | 156.8745 | 184.8130 | 192.3335 | 199.1665 | 97.8960 | special | 0.50899 | 0.50899 | 0.81564 | direct, strong, special |
| CT/adverse/4771048 | 389.7290 | 399.7290 | 403.2705 | 688.9165 | 458.9375 | direct | 0.96642 | 1.13804 | 0.96642 | direct, strong |
| CT/adverse/4614655 | 354.4795 | 354.7710 | 351.7915 | 606.3125 | 408.1875 | direct | 1.00764 | 1.16031 | 1.00764 | none |
| CU/adverse/4771048 | 263.2290 | 324.9375 | 308.2500 | 249.3335 | 273.6250 | competitor | 0.80887 | 0.88767 | 0.85395 | direct, competitor, special |
| CU/adverse/4614655 | 255.7915 | 316.5000 | 304.8545 | 257.0630 | 278.3125 | direct | 0.83906 | 0.91294 | 0.83906 | direct, competitor, special |

### 3.15 · adverse · microseconds per job

| Job | Direct | Strong | Opt | Rival | Special | Fastest label | Fastest/Opt | Special/Opt | Base/Opt | Faster methods |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A/adverse/4771048 | 59.7290 | 87.1880 | 79.3750 | 59.8745 | 101.0830 | direct | 0.75249 | 1.27349 | 0.75249 | direct, competitor |
| A/adverse/4614655 | 57.2295 | 83.6250 | 78.7915 | 56.2085 | 98.4795 | competitor | 0.71338 | 1.24987 | 0.72634 | direct, competitor |
| B/adverse/4771048 | 11.0630 | 24.0830 | 27.0205 | 23.0415 | 13.6040 | direct | 0.40943 | 0.50347 | 0.40943 | direct, strong, competitor, special |
| B/adverse/4614655 | 9.8750 | 21.0830 | 23.6875 | 20.9585 | 11.9580 | direct | 0.41689 | 0.50482 | 0.41689 | direct, strong, competitor, special |
| C/adverse/4771048 | 156.9580 | 173.8330 | 176.1250 | 88.6045 | 82.5205 | special | 0.46853 | 0.46853 | 0.89117 | direct, strong, competitor, special |
| C/adverse/4614655 | 170.6250 | 183.1460 | 187.6250 | 91.0830 | 90.3125 | special | 0.48135 | 0.48135 | 0.90939 | direct, strong, competitor, special |
| D/adverse/4771048 | 13.5415 | 107.2085 | 145.8335 | 18.1665 | 11.2915 | special | 0.07743 | 0.07743 | 0.09286 | direct, strong, competitor, special |
| D/adverse/4614655 | 14.5835 | 116.9580 | 162.7500 | 19.3745 | 12.4375 | special | 0.07642 | 0.07642 | 0.08961 | direct, strong, competitor, special |
| E/adverse/4771048 | 39.2080 | 67.9580 | 73.4165 | 56.3960 | 32.5625 | special | 0.44353 | 0.44353 | 0.53405 | direct, strong, competitor, special |
| E/adverse/4614655 | 32.9580 | 58.6665 | 60.0415 | 46.5630 | 27.2290 | special | 0.45350 | 0.45350 | 0.54892 | direct, strong, competitor, special |
| F/adverse/4771048 | 209.6875 | 92.8330 | 107.3540 | 72.2290 | 215.6250 | competitor | 0.67281 | 2.00854 | 0.86474 | strong, competitor |
| F/adverse/4614655 | 201.1245 | 84.1255 | 102.8955 | 66.5625 | 167.2290 | competitor | 0.64689 | 1.62523 | 0.81758 | strong, competitor |
| G/adverse/4771048 | 27.9370 | 92.0420 | 77.5000 | 107.4375 | 22.8955 | special | 0.29543 | 0.29543 | 0.36048 | direct, special |
| G/adverse/4614655 | 28.7090 | 87.3540 | 77.6875 | 100.2085 | 21.9170 | special | 0.28212 | 0.28212 | 0.36954 | direct, special |
| H/adverse/4771048 | 783.8955 | 280.9375 | 286.6460 | 207.4790 | 286.2080 | competitor | 0.72382 | 0.99847 | 0.98009 | strong, competitor, special |
| H/adverse/4614655 | 709.4795 | 260.4370 | 268.7295 | 188.3125 | 264.9790 | competitor | 0.70075 | 0.98604 | 0.96914 | strong, competitor, special |
| I/adverse/4771048 | 140.8130 | 16.6665 | 16.7705 | 16.7915 | 10.6045 | special | 0.63233 | 0.63233 | 0.99380 | strong, special |
| I/adverse/4614655 | 139.0000 | 17.7290 | 18.2290 | 17.9170 | 10.5415 | special | 0.57828 | 0.57828 | 0.97257 | strong, competitor, special |
| J/adverse/4771048 | 364.9790 | 468.4795 | 201.4790 | 175.6460 | 389.1670 | competitor | 0.87178 | 1.93155 | 1.81150 | competitor |
| J/adverse/4614655 | 366.2500 | 456.4790 | 198.8125 | 174.9370 | 386.1460 | competitor | 0.87991 | 1.94226 | 1.84219 | competitor |
| K/adverse/4771048 | 972.8750 | 1336.2295 | 1308.0210 | 941.1670 | 873.1455 | special | 0.66753 | 0.66753 | 0.74378 | direct, competitor, special |
| K/adverse/4614655 | 949.1665 | 1316.2500 | 1304.6665 | 942.9790 | 871.6045 | special | 0.66807 | 0.66807 | 0.72752 | direct, competitor, special |
| L/adverse/4771048 | 48.6250 | 108.2295 | 108.4585 | 69.6460 | 31.5420 | special | 0.29082 | 0.29082 | 0.44833 | direct, strong, competitor, special |
| L/adverse/4614655 | 49.9165 | 106.8335 | 106.4165 | 68.5830 | 31.6460 | special | 0.29738 | 0.29738 | 0.46907 | direct, competitor, special |
| M/adverse/4771048 | 844.9375 | 453.7085 | 27.2505 | 25.3130 | 6.3745 | special | 0.23392 | 0.23392 | 16.64955 | competitor, special |
| M/adverse/4614655 | 809.3120 | 442.3125 | 26.3960 | 25.0830 | 6.0420 | special | 0.22890 | 0.22890 | 16.75680 | competitor, special |
| N/adverse/4771048 | 70.8330 | 76.6045 | 78.3750 | 44.2080 | 18.7920 | special | 0.23977 | 0.23977 | 0.90377 | direct, strong, competitor, special |
| N/adverse/4614655 | 72.2915 | 76.7710 | 76.5205 | 44.3125 | 19.6665 | special | 0.25701 | 0.25701 | 0.94473 | direct, competitor, special |
| O/adverse/4771048 | 26.8335 | 152.6250 | 153.1670 | 12.5415 | 15.9790 | competitor | 0.08188 | 0.10432 | 0.17519 | direct, strong, competitor, special |
| O/adverse/4614655 | 29.8750 | 151.3540 | 151.5835 | 12.7500 | 15.7710 | competitor | 0.08411 | 0.10404 | 0.19709 | direct, strong, competitor, special |
| P/adverse/4771048 | 280.9585 | 170.7495 | 170.4375 | 561.9790 | 120.8335 | special | 0.70896 | 0.70896 | 1.00183 | special |
| P/adverse/4614655 | 274.9790 | 165.8330 | 167.6670 | 620.0830 | 120.3120 | special | 0.71757 | 0.71757 | 0.98906 | strong, special |
| Q/adverse/4771048 | 16.5005 | 39.9165 | 18.5210 | 23.0000 | 44.6255 | direct | 0.89091 | 2.40945 | 0.89091 | direct |
| Q/adverse/4614655 | 16.3960 | 39.8755 | 18.5625 | 22.7915 | 44.8125 | direct | 0.88329 | 2.41414 | 0.88329 | direct |
| R/adverse/4771048 | 17.5830 | 26.8330 | 32.3330 | 7.2505 | 10.8750 | competitor | 0.22424 | 0.33634 | 0.54381 | direct, strong, competitor, special |
| R/adverse/4614655 | 17.1880 | 26.6880 | 32.2710 | 7.5420 | 10.4790 | competitor | 0.23371 | 0.32472 | 0.53261 | direct, strong, competitor, special |
| S/adverse/4771048 | 44.3965 | 111.6455 | 518.9370 | 48.0415 | 190.9375 | direct | 0.08555 | 0.36794 | 0.08555 | direct, strong, competitor, special |
| S/adverse/4614655 | 43.3130 | 64.5830 | 503.9790 | 48.5625 | 188.2915 | direct | 0.08594 | 0.37361 | 0.08594 | direct, strong, competitor, special |
| T/adverse/4771048 | 935.2500 | 249.4790 | 254.3960 | 401.3125 | 107.8750 | special | 0.42404 | 0.42404 | 0.98067 | strong, special |
| T/adverse/4614655 | 979.3755 | 236.1660 | 239.2295 | 399.4375 | 107.8330 | special | 0.45075 | 0.45075 | 0.98719 | strong, special |
| U/adverse/4771048 | 449.8545 | 366.1045 | 683.8960 | 145.7090 | 141.5000 | special | 0.20690 | 0.20690 | 0.53532 | direct, strong, competitor, special |
| U/adverse/4614655 | 414.2290 | 209.1875 | 348.9170 | 126.0415 | 123.6250 | special | 0.35431 | 0.35431 | 0.59953 | strong, competitor, special |
| V/adverse/4771048 | 407.0000 | 573.6880 | 434.6455 | 45.4170 | 47.3545 | competitor | 0.10449 | 0.10895 | 0.93640 | direct, competitor, special |
| V/adverse/4614655 | 391.7290 | 562.8960 | 426.0000 | 44.0625 | 46.3120 | competitor | 0.10343 | 0.10871 | 0.91955 | direct, competitor, special |
| W/adverse/4771048 | 242.9165 | 435.1460 | 626.3540 | 358.1455 | 681.0835 | direct | 0.38783 | 1.08738 | 0.38783 | direct, strong, competitor |
| W/adverse/4614655 | 245.6250 | 424.1460 | 587.7085 | 351.6665 | 672.7915 | direct | 0.41794 | 1.14477 | 0.41794 | direct, strong, competitor |
| X/adverse/4771048 | 173.0420 | 150.5205 | 177.2920 | 206.9170 | 122.8335 | special | 0.69283 | 0.69283 | 0.84900 | direct, strong, special |
| X/adverse/4614655 | 179.9790 | 168.4375 | 187.2710 | 222.8545 | 124.2710 | special | 0.66359 | 0.66359 | 0.89943 | direct, strong, special |
| Y/adverse/4771048 | 740.1870 | 993.6040 | 972.4380 | 788.0630 | 708.6875 | special | 0.72877 | 0.72877 | 0.76117 | direct, competitor, special |
| Y/adverse/4614655 | 656.5210 | 849.7290 | 869.9370 | 693.1875 | 604.8535 | special | 0.69528 | 0.69528 | 0.75468 | direct, strong, competitor, special |
| Z/adverse/4771048 | 43.3955 | 48.6040 | 61.7295 | 45.2290 | 32.7500 | special | 0.53054 | 0.53054 | 0.70299 | direct, strong, competitor, special |
| Z/adverse/4614655 | 39.4375 | 42.8750 | 55.2920 | 43.0415 | 28.6045 | special | 0.51734 | 0.51734 | 0.71326 | direct, strong, competitor, special |
| AA/adverse/4771048 | 200.1875 | 225.6875 | 205.2915 | 213.2920 | 158.3130 | special | 0.77116 | 0.77116 | 0.97514 | direct, special |
| AA/adverse/4614655 | 190.1045 | 214.7495 | 198.2915 | 204.9790 | 143.7080 | special | 0.72473 | 0.72473 | 0.95871 | direct, special |
| AB/adverse/4771048 | 602.0205 | 571.0620 | 699.9165 | 501.1045 | 295.1250 | special | 0.42166 | 0.42166 | 0.81590 | direct, strong, competitor, special |
| AB/adverse/4614655 | 474.0625 | 484.1250 | 551.6455 | 430.5625 | 241.5620 | special | 0.43789 | 0.43789 | 0.85936 | direct, strong, competitor, special |
| AC/adverse/4771048 | 9.2085 | 10.9375 | 18.8540 | 19.4580 | 9.6250 | direct | 0.48841 | 0.51050 | 0.48841 | direct, strong, special |
| AC/adverse/4614655 | 8.9165 | 10.8545 | 18.7295 | 18.7920 | 9.7085 | direct | 0.47607 | 0.51835 | 0.47607 | direct, strong, special |
| AD/adverse/4771048 | 278.7915 | 139.4590 | 168.6880 | 182.9790 | 13.3745 | special | 0.07929 | 0.07929 | 0.82673 | strong, special |
| AD/adverse/4614655 | 276.9375 | 128.0625 | 153.3755 | 160.3335 | 12.4170 | special | 0.08096 | 0.08096 | 0.83496 | strong, special |
| AE/adverse/4771048 | 74.3750 | 110.8125 | 187.6875 | 118.5205 | 33.5210 | special | 0.17860 | 0.17860 | 0.39627 | direct, strong, competitor, special |
| AE/adverse/4614655 | 74.0205 | 111.2500 | 188.3120 | 109.8330 | 30.3330 | special | 0.16108 | 0.16108 | 0.39307 | direct, strong, competitor, special |
| AF/adverse/4771048 | 9.4790 | 10.0835 | 7.1460 | 7.6040 | 2.9585 | special | 0.41401 | 0.41401 | 1.32648 | special |
| AF/adverse/4614655 | 14.6045 | 14.6250 | 11.9580 | 11.0415 | 5.0830 | special | 0.42507 | 0.42507 | 1.22132 | competitor, special |
| AG/adverse/4771048 | 671.7915 | 969.8125 | 1134.1040 | 791.5210 | 492.5630 | special | 0.43432 | 0.43432 | 0.59235 | direct, strong, competitor, special |
| AG/adverse/4614655 | 726.7290 | 1097.9165 | 1216.9790 | 854.7915 | 541.6875 | special | 0.44511 | 0.44511 | 0.59716 | direct, strong, competitor, special |
| AH/adverse/4771048 | 948.4380 | 739.0415 | 1652.2290 | 219.9375 | 193.1040 | special | 0.11687 | 0.11687 | 0.44730 | direct, strong, competitor, special |
| AH/adverse/4614655 | 871.2710 | 654.3535 | 1495.6870 | 207.0420 | 188.3965 | special | 0.12596 | 0.12596 | 0.43749 | direct, strong, competitor, special |
| AI/adverse/4771048 | 182.4795 | 193.1250 | 238.0415 | 200.3335 | 174.6255 | special | 0.73359 | 0.73359 | 0.76659 | direct, strong, competitor, special |
| AI/adverse/4614655 | 178.9790 | 186.4580 | 268.9170 | 197.0000 | 172.3330 | special | 0.64084 | 0.64084 | 0.66555 | direct, strong, competitor, special |
| AJ/adverse/4771048 | 271.1875 | 327.5415 | 290.3545 | 250.2295 | 263.6670 | competitor | 0.86181 | 0.90809 | 0.93399 | direct, competitor, special |
| AJ/adverse/4614655 | 285.1665 | 344.2500 | 302.4790 | 268.9375 | 268.5835 | special | 0.88794 | 0.88794 | 0.94276 | direct, competitor, special |
| AK/adverse/4771048 | 60.2085 | 70.3540 | 127.8125 | 87.8120 | 65.7705 | direct | 0.47107 | 0.51459 | 0.47107 | direct, strong, competitor, special |
| AK/adverse/4614655 | 64.3330 | 80.1460 | 138.1045 | 97.0415 | 68.8335 | direct | 0.46583 | 0.49842 | 0.46583 | direct, strong, competitor, special |
| AL/adverse/4771048 | 61.4795 | 35.9165 | 43.8960 | 37.4580 | 14.6875 | special | 0.33460 | 0.33460 | 0.81822 | strong, competitor, special |
| AL/adverse/4614655 | 48.3955 | 28.0000 | 40.0830 | 33.4580 | 13.4160 | special | 0.33471 | 0.33471 | 0.69855 | strong, competitor, special |
| AM/adverse/4771048 | 138.7080 | 161.3745 | 176.5205 | 95.3750 | 33.3335 | special | 0.18884 | 0.18884 | 0.78579 | direct, strong, competitor, special |
| AM/adverse/4614655 | 140.8335 | 164.5210 | 178.0210 | 104.3335 | 37.4790 | special | 0.21053 | 0.21053 | 0.79111 | direct, strong, competitor, special |
| AN/adverse/4771048 | 162.3125 | 168.2080 | 180.1460 | 133.9790 | 142.8960 | competitor | 0.74372 | 0.79322 | 0.90101 | direct, strong, competitor, special |
| AN/adverse/4614655 | 147.6040 | 153.5840 | 171.6465 | 123.6460 | 131.7705 | competitor | 0.72035 | 0.76769 | 0.85993 | direct, strong, competitor, special |
| AO/adverse/4771048 | 26.1255 | 28.2910 | 31.6045 | 5.2080 | 4.9795 | special | 0.15756 | 0.15756 | 0.82664 | direct, strong, competitor, special |
| AO/adverse/4614655 | 28.2710 | 27.3540 | 31.2080 | 5.6665 | 5.4585 | special | 0.17491 | 0.17491 | 0.87651 | direct, strong, competitor, special |
| AP/adverse/4771048 | 265.9580 | 216.0835 | 287.1460 | 193.1870 | 44.6245 | special | 0.15541 | 0.15541 | 0.75252 | direct, strong, competitor, special |
| AP/adverse/4614655 | 276.2915 | 237.5415 | 292.8120 | 206.1250 | 59.5835 | special | 0.20349 | 0.20349 | 0.81124 | direct, strong, competitor, special |
| AQ/adverse/4771048 | 336.9795 | 68.0210 | 228.2920 | 71.7710 | 37.2085 | special | 0.16299 | 0.16299 | 0.29796 | strong, competitor, special |
| AQ/adverse/4614655 | 452.5415 | 98.6045 | 405.7500 | 115.8545 | 40.2920 | special | 0.09930 | 0.09930 | 0.24302 | strong, competitor, special |
| AR/adverse/4771048 | 1646.2290 | 1883.8955 | 1909.6045 | 1968.1045 | 1695.9785 | direct | 0.86208 | 0.88813 | 0.86208 | direct, strong, special |
| AR/adverse/4614655 | 1579.3125 | 1746.7500 | 1826.2080 | 1846.0415 | 1591.3955 | direct | 0.86480 | 0.87142 | 0.86480 | direct, strong, special |
| AS/adverse/4771048 | 27.0415 | 70.5415 | 55.2915 | 36.2290 | 18.9165 | special | 0.34212 | 0.34212 | 0.48907 | direct, competitor, special |
| AS/adverse/4614655 | 31.1455 | 92.0835 | 62.5625 | 40.7500 | 22.4165 | special | 0.35831 | 0.35831 | 0.49783 | direct, competitor, special |
| AT/adverse/4771048 | 98.3125 | 131.7920 | 134.7085 | 157.9375 | 130.2290 | direct | 0.72982 | 0.96675 | 0.72982 | direct, strong, special |
| AT/adverse/4614655 | 95.8335 | 127.7915 | 132.5205 | 154.3540 | 128.5000 | direct | 0.72316 | 0.96966 | 0.72316 | direct, strong, special |
| AU/adverse/4771048 | 49.0005 | 74.5000 | 68.2500 | 45.0835 | 38.6875 | special | 0.56685 | 0.56685 | 0.71796 | direct, competitor, special |
| AU/adverse/4614655 | 52.9375 | 80.2710 | 65.5205 | 48.9165 | 41.5000 | special | 0.63339 | 0.63339 | 0.80795 | direct, competitor, special |
| AV/adverse/4771048 | 253.6875 | 218.2705 | 227.7710 | 402.7080 | 51.5210 | special | 0.22620 | 0.22620 | 0.95829 | strong, special |
| AV/adverse/4614655 | 261.4585 | 225.2710 | 240.1665 | 566.9790 | 53.8750 | special | 0.22432 | 0.22432 | 0.93798 | strong, special |
| AW/adverse/4771048 | 192.9790 | 215.0415 | 206.3540 | 172.5835 | 201.9790 | competitor | 0.83635 | 0.97880 | 0.93518 | direct, competitor, special |
| AW/adverse/4614655 | 162.1250 | 177.2915 | 167.8960 | 141.8545 | 164.7290 | competitor | 0.84490 | 0.98114 | 0.96563 | direct, competitor, special |
| AX/adverse/4771048 | 155.7920 | 175.3745 | 181.7495 | 146.4165 | 129.9170 | special | 0.71481 | 0.71481 | 0.85718 | direct, strong, competitor, special |
| AX/adverse/4614655 | 100.1040 | 98.6245 | 108.9585 | 89.5210 | 96.6875 | competitor | 0.82161 | 0.88738 | 0.90516 | direct, strong, competitor, special |
| AY/adverse/4771048 | 52.6660 | 60.5625 | 60.1880 | 38.3955 | 33.5835 | special | 0.55798 | 0.55798 | 0.87502 | direct, competitor, special |
| AY/adverse/4614655 | 56.6670 | 63.8545 | 65.1250 | 41.5620 | 34.1665 | special | 0.52463 | 0.52463 | 0.87013 | direct, strong, competitor, special |
| AZ/adverse/4771048 | 123.0420 | 133.9795 | 166.0620 | 171.5835 | 46.8960 | special | 0.28240 | 0.28240 | 0.74094 | direct, strong, special |
| AZ/adverse/4614655 | 156.2495 | 167.1670 | 209.2295 | 215.8750 | 54.8125 | special | 0.26197 | 0.26197 | 0.74679 | direct, strong, special |
| BA/adverse/4771048 | 14.9580 | 14.6875 | 35.8955 | 15.3540 | 10.5625 | special | 0.29426 | 0.29426 | 0.40917 | direct, strong, competitor, special |
| BA/adverse/4614655 | 8.4165 | 9.1250 | 21.7710 | 10.6040 | 7.1045 | special | 0.32633 | 0.32633 | 0.38659 | direct, strong, competitor, special |
| BB/adverse/4771048 | 355.0620 | 499.3125 | 418.6880 | 355.9165 | 365.6670 | direct | 0.84803 | 0.87336 | 0.84803 | direct, competitor, special |
| BB/adverse/4614655 | 478.6670 | 612.4375 | 546.5000 | 689.8750 | 525.6665 | direct | 0.87588 | 0.96188 | 0.87588 | direct, special |
| BC/adverse/4771048 | 104.2920 | 218.1875 | 286.4585 | 248.0210 | 190.9375 | direct | 0.36407 | 0.66655 | 0.36407 | direct, strong, competitor, special |
| BC/adverse/4614655 | 102.8540 | 208.4165 | 262.7290 | 234.5415 | 170.1460 | direct | 0.39148 | 0.64761 | 0.39148 | direct, strong, competitor, special |
| BD/adverse/4771048 | 89.0000 | 68.4995 | 121.4790 | 107.9585 | 23.8540 | special | 0.19636 | 0.19636 | 0.56388 | direct, strong, competitor, special |
| BD/adverse/4614655 | 87.5210 | 69.6040 | 110.7080 | 97.5835 | 24.2705 | special | 0.21923 | 0.21923 | 0.62872 | direct, strong, competitor, special |
| BE/adverse/4771048 | 560.3750 | 814.5835 | 744.9170 | 598.5620 | 288.6670 | special | 0.38752 | 0.38752 | 0.75227 | direct, competitor, special |
| BE/adverse/4614655 | 609.4585 | 872.3130 | 825.2290 | 647.0620 | 315.1665 | special | 0.38191 | 0.38191 | 0.73853 | direct, competitor, special |
| BF/adverse/4771048 | 50.6665 | 59.1460 | 58.8125 | 47.8330 | 46.8540 | special | 0.79667 | 0.79667 | 0.86149 | direct, competitor, special |
| BF/adverse/4614655 | 38.0000 | 47.1875 | 47.3955 | 35.8545 | 33.4790 | special | 0.70638 | 0.70638 | 0.80176 | direct, strong, competitor, special |
| BG/adverse/4771048 | 120.7085 | 127.5210 | 126.8545 | 123.7915 | 212.4795 | direct | 0.95155 | 1.67499 | 0.95155 | direct, competitor |
| BG/adverse/4614655 | 118.7710 | 124.0830 | 129.5415 | 120.7295 | 201.0210 | direct | 0.91686 | 1.55179 | 0.91686 | direct, strong, competitor |
| BH/adverse/4771048 | 302.3750 | 76.8955 | 92.8335 | 176.8540 | 25.6250 | special | 0.27603 | 0.27603 | 0.82832 | strong, special |
| BH/adverse/4614655 | 302.1665 | 81.5415 | 96.7710 | 173.0005 | 26.3125 | special | 0.27190 | 0.27190 | 0.84262 | strong, special |
| BI/adverse/4771048 | 114.7710 | 250.8335 | 159.5630 | 117.3960 | 172.9375 | direct | 0.71928 | 1.08382 | 0.71928 | direct, competitor |
| BI/adverse/4614655 | 116.5630 | 273.3545 | 160.0415 | 122.8955 | 174.7710 | direct | 0.72833 | 1.09204 | 0.72833 | direct, competitor |
| BJ/adverse/4771048 | 42.6665 | 131.9170 | 197.5000 | 46.8335 | 58.6045 | direct | 0.21603 | 0.29673 | 0.21603 | direct, strong, competitor, special |
| BJ/adverse/4614655 | 43.2295 | 135.1870 | 413.5215 | 43.9590 | 59.6670 | direct | 0.10454 | 0.14429 | 0.10454 | direct, strong, competitor, special |
| BK/adverse/4771048 | 521.0215 | 434.5835 | 453.8125 | 35.8745 | 30.6460 | special | 0.06753 | 0.06753 | 0.95763 | strong, competitor, special |
| BK/adverse/4614655 | 500.5420 | 478.7290 | 452.1875 | 34.3125 | 42.7705 | competitor | 0.07588 | 0.09459 | 1.05870 | competitor, special |
| BL/adverse/4771048 | 458.9580 | 473.1875 | 606.3335 | 397.6665 | 1085.2920 | competitor | 0.65585 | 1.78993 | 0.75694 | direct, strong, competitor |
| BL/adverse/4614655 | 443.7915 | 434.6245 | 533.3330 | 395.9165 | 1043.2295 | competitor | 0.74234 | 1.95606 | 0.81492 | direct, strong, competitor |
| BM/adverse/4771048 | 453.4790 | 325.2910 | 377.2500 | 384.7085 | 126.0210 | special | 0.33405 | 0.33405 | 0.86227 | strong, special |
| BM/adverse/4614655 | 369.7500 | 291.0625 | 341.2290 | 350.4375 | 156.2500 | special | 0.45790 | 0.45790 | 0.85298 | strong, special |
| BN/adverse/4771048 | 143.7295 | 161.8540 | 167.5420 | 91.2285 | 130.7290 | competitor | 0.54451 | 0.78028 | 0.85787 | direct, strong, competitor, special |
| BN/adverse/4614655 | 135.6045 | 148.4375 | 161.6875 | 84.4790 | 122.0210 | competitor | 0.52248 | 0.75467 | 0.83868 | direct, strong, competitor, special |
| BO/adverse/4771048 | 15.5210 | 60.5000 | 17.5415 | 89.8125 | 37.7920 | direct | 0.88482 | 2.15443 | 0.88482 | direct |
| BO/adverse/4614655 | 15.0835 | 62.0000 | 17.2500 | 89.1250 | 38.5830 | direct | 0.87441 | 2.23670 | 0.87441 | direct |
| BP/adverse/4771048 | 74.7915 | 41.2915 | 41.6665 | 42.7710 | 11.1875 | special | 0.26850 | 0.26850 | 0.99100 | strong, special |
| BP/adverse/4614655 | 72.3130 | 40.3545 | 40.7295 | 41.9170 | 10.8540 | special | 0.26649 | 0.26649 | 0.99079 | strong, special |
| BQ/adverse/4771048 | 434.9585 | 313.6045 | 314.4170 | 314.8750 | 323.5000 | strong | 0.99742 | 1.02889 | 0.99742 | strong |
| BQ/adverse/4614655 | 456.9995 | 325.7920 | 330.0205 | 325.7290 | 331.4585 | competitor | 0.98700 | 1.00436 | 0.98719 | strong, competitor |
| BR/adverse/4771048 | 530.6460 | 272.0830 | 268.0210 | 80.3130 | 55.2710 | special | 0.20622 | 0.20622 | 1.01516 | competitor, special |
| BR/adverse/4614655 | 796.4790 | 331.1880 | 341.8955 | 95.0415 | 62.6665 | special | 0.18329 | 0.18329 | 0.96868 | strong, competitor, special |
| BS/adverse/4771048 | 1054.1040 | 1347.3125 | 879.4375 | 606.5205 | 94.0005 | special | 0.10689 | 0.10689 | 1.19861 | competitor, special |
| BS/adverse/4614655 | 931.4580 | 943.2080 | 741.2285 | 547.7705 | 86.4370 | special | 0.11661 | 0.11661 | 1.25664 | competitor, special |
| BT/adverse/4771048 | 41.8540 | 97.0210 | 213.7085 | 63.2915 | 49.0420 | direct | 0.19585 | 0.22948 | 0.19585 | direct, strong, competitor, special |
| BT/adverse/4614655 | 41.9370 | 95.3120 | 217.5420 | 80.2705 | 47.4790 | direct | 0.19278 | 0.21825 | 0.19278 | direct, strong, competitor, special |
| BU/adverse/4771048 | 240.7285 | 247.9790 | 254.5625 | 302.7500 | 145.6670 | special | 0.57222 | 0.57222 | 0.94566 | direct, strong, special |
| BU/adverse/4614655 | 227.1045 | 232.6460 | 251.3960 | 290.9165 | 134.5830 | special | 0.53534 | 0.53534 | 0.90337 | direct, strong, special |
| BV/adverse/4771048 | 37.0210 | 32.5000 | 35.6460 | 29.9165 | 20.7080 | special | 0.58093 | 0.58093 | 0.91174 | strong, competitor, special |
| BV/adverse/4614655 | 40.9170 | 34.0630 | 35.7710 | 34.8750 | 27.1665 | special | 0.75946 | 0.75946 | 0.95225 | strong, competitor, special |
| BW/adverse/4771048 | 242.3750 | 816.8750 | 792.5000 | 266.2085 | 366.5835 | direct | 0.30584 | 0.46257 | 0.30584 | direct, competitor, special |
| BW/adverse/4614655 | 227.1875 | 741.8540 | 719.6045 | 253.1250 | 370.7500 | direct | 0.31571 | 0.51521 | 0.31571 | direct, competitor, special |
| BX/adverse/4771048 | 93.8745 | 23.2290 | 24.3960 | 12.8330 | 12.3540 | special | 0.50639 | 0.50639 | 0.95216 | strong, competitor, special |
| BX/adverse/4614655 | 89.8540 | 22.8125 | 23.7290 | 12.9580 | 12.2085 | special | 0.51450 | 0.51450 | 0.96138 | strong, competitor, special |
| BY/adverse/4771048 | 85.1670 | 36.7500 | 36.4585 | 40.7915 | 63.0625 | strong | 1.00800 | 1.72971 | 1.00800 | none |
| BY/adverse/4614655 | 79.0210 | 30.0625 | 32.5625 | 33.7915 | 54.2080 | strong | 0.92322 | 1.66474 | 0.92322 | strong |
| BZ/adverse/4771048 | 204.6670 | 809.3960 | 1028.1460 | 288.5205 | 139.4585 | special | 0.13564 | 0.13564 | 0.19906 | direct, strong, competitor, special |
| BZ/adverse/4614655 | 203.5625 | 813.2915 | 1027.2505 | 281.8745 | 140.3750 | special | 0.13665 | 0.13665 | 0.19816 | direct, strong, competitor, special |
| CA/adverse/4771048 | 29.7705 | 27.8745 | 50.2500 | 35.0420 | 37.3130 | strong | 0.55472 | 0.74255 | 0.55472 | direct, strong, competitor, special |
| CA/adverse/4614655 | 32.3125 | 31.4375 | 40.6455 | 37.0205 | 42.9790 | strong | 0.77346 | 1.05741 | 0.77346 | direct, strong, competitor |
| CB/adverse/4771048 | 221.8125 | 64.8335 | 88.5000 | 5.1875 | 6.1455 | competitor | 0.05862 | 0.06944 | 0.73258 | strong, competitor, special |
| CB/adverse/4614655 | 225.1250 | 63.1250 | 88.2705 | 5.0000 | 14.6875 | competitor | 0.05664 | 0.16639 | 0.71513 | strong, competitor, special |
| CC/adverse/4771048 | 39.1670 | 16.5415 | 31.5835 | 32.8960 | 36.4375 | strong | 0.52374 | 1.15369 | 0.52374 | strong |
| CC/adverse/4614655 | 28.4790 | 16.7500 | 32.8545 | 32.1245 | 38.1665 | strong | 0.50982 | 1.16168 | 0.50982 | direct, strong, competitor |
| CD/adverse/4771048 | 59.2085 | 125.7495 | 150.5630 | 103.3335 | 59.0005 | special | 0.39187 | 0.39187 | 0.39325 | direct, strong, competitor, special |
| CD/adverse/4614655 | 53.3125 | 67.8125 | 68.7495 | 80.5420 | 53.6875 | direct | 0.77546 | 0.78091 | 0.77546 | direct, strong, special |
| CE/adverse/4771048 | 49.5420 | 57.1665 | 83.3750 | 64.5415 | 19.4795 | special | 0.23364 | 0.23364 | 0.59421 | direct, strong, competitor, special |
| CE/adverse/4614655 | 41.5830 | 55.9370 | 91.5210 | 62.7710 | 17.6875 | special | 0.19326 | 0.19326 | 0.45435 | direct, strong, competitor, special |
| CF/adverse/4771048 | 12.4165 | 11.6870 | 13.6460 | 11.6665 | 36.3750 | competitor | 0.85494 | 2.66562 | 0.85644 | direct, strong, competitor |
| CF/adverse/4614655 | 13.3750 | 12.1045 | 17.6460 | 12.4375 | 38.7710 | strong | 0.68596 | 2.19716 | 0.68596 | direct, strong, competitor |
| CG/adverse/4771048 | 124.3960 | 121.0835 | 119.1460 | 32.7915 | 17.9585 | special | 0.15073 | 0.15073 | 1.01626 | competitor, special |
| CG/adverse/4614655 | 125.0205 | 119.4795 | 118.6460 | 33.3540 | 17.9165 | special | 0.15101 | 0.15101 | 1.00703 | competitor, special |
| CH/adverse/4771048 | 509.0415 | 30.0420 | 41.3960 | 37.3960 | 13.2710 | special | 0.32059 | 0.32059 | 0.72572 | strong, competitor, special |
| CH/adverse/4614655 | 512.3540 | 27.7505 | 40.2915 | 33.8545 | 10.7500 | special | 0.26681 | 0.26681 | 0.68874 | strong, competitor, special |
| CI/adverse/4771048 | 441.5420 | 607.1250 | 432.9165 | 653.4170 | 83.9785 | special | 0.19398 | 0.19398 | 1.01992 | special |
| CI/adverse/4614655 | 445.6665 | 613.3960 | 445.0630 | 654.4795 | 88.1250 | special | 0.19801 | 0.19801 | 1.00136 | special |
| CJ/adverse/4771048 | 167.5000 | 128.8750 | 136.9585 | 65.2500 | 39.9790 | special | 0.29191 | 0.29191 | 0.94098 | strong, competitor, special |
| CJ/adverse/4614655 | 149.2505 | 114.0205 | 128.9165 | 56.7915 | 39.1665 | special | 0.30381 | 0.30381 | 0.88445 | strong, competitor, special |
| CK/adverse/4771048 | 110.6040 | 101.6875 | 116.3540 | 217.3960 | 73.6660 | special | 0.63312 | 0.63312 | 0.87395 | direct, strong, special |
| CK/adverse/4614655 | 91.3755 | 84.4580 | 99.0830 | 199.2080 | 69.0625 | special | 0.69702 | 0.69702 | 0.85240 | direct, strong, special |
| CL/adverse/4771048 | 265.4165 | 244.9585 | 264.2920 | 147.7295 | 245.7290 | competitor | 0.55896 | 0.92976 | 0.92685 | strong, competitor, special |
| CL/adverse/4614655 | 274.0000 | 248.6045 | 256.2710 | 149.7710 | 250.4790 | competitor | 0.58442 | 0.97740 | 0.97008 | strong, competitor, special |
| CM/adverse/4771048 | 161.5205 | 184.8330 | 162.3960 | 78.1880 | 100.5830 | competitor | 0.48147 | 0.61937 | 0.99461 | direct, competitor, special |
| CM/adverse/4614655 | 165.2085 | 193.0420 | 166.5830 | 82.8745 | 102.4170 | competitor | 0.49750 | 0.61481 | 0.99175 | direct, competitor, special |
| CN/adverse/4771048 | 49.5625 | 55.1465 | 60.8125 | 32.2710 | 34.7495 | competitor | 0.53066 | 0.57142 | 0.81501 | direct, strong, competitor, special |
| CN/adverse/4614655 | 39.7080 | 57.5210 | 79.5210 | 26.3750 | 27.7505 | competitor | 0.33167 | 0.34897 | 0.49934 | direct, strong, competitor, special |
| CO/adverse/4771048 | 125.7915 | 69.6875 | 75.8340 | 81.0625 | 72.7500 | strong | 0.91895 | 0.95933 | 0.91895 | strong, special |
| CO/adverse/4614655 | 123.5835 | 67.9165 | 75.8540 | 77.6250 | 70.3340 | strong | 0.89536 | 0.92723 | 0.89536 | strong, special |
| CP/adverse/4771048 | 157.3330 | 6.5000 | 28.2705 | 9.2920 | 7.1870 | strong | 0.22992 | 0.25422 | 0.22992 | strong, competitor, special |
| CP/adverse/4614655 | 149.6040 | 7.7080 | 28.4165 | 10.8330 | 8.3545 | strong | 0.27125 | 0.29400 | 0.27125 | strong, competitor, special |
| CQ/adverse/4771048 | 209.9580 | 338.9165 | 245.5830 | 44.7915 | 44.5830 | special | 0.18154 | 0.18154 | 0.85494 | direct, competitor, special |
| CQ/adverse/4614655 | 215.6460 | 343.6670 | 259.9170 | 45.1460 | 50.4995 | competitor | 0.17369 | 0.19429 | 0.82967 | direct, competitor, special |
| CR/adverse/4771048 | 109.5835 | 96.8750 | 95.6460 | 115.5625 | 54.6875 | special | 0.57177 | 0.57177 | 1.01285 | special |
| CR/adverse/4614655 | 113.0420 | 99.7915 | 101.4165 | 120.9795 | 58.9375 | special | 0.58114 | 0.58114 | 0.98398 | strong, special |
| CS/adverse/4771048 | 143.9580 | 163.2710 | 180.1040 | 166.7295 | 103.6045 | special | 0.57525 | 0.57525 | 0.79930 | direct, strong, competitor, special |
| CS/adverse/4614655 | 115.0410 | 143.2500 | 150.7710 | 151.0835 | 90.9170 | special | 0.60301 | 0.60301 | 0.76302 | direct, strong, special |
| CT/adverse/4771048 | 292.3335 | 302.0000 | 301.2495 | 498.0415 | 349.3960 | direct | 0.97040 | 1.15982 | 0.97040 | direct |
| CT/adverse/4614655 | 265.9165 | 271.8130 | 273.2705 | 456.9170 | 320.5420 | direct | 0.97309 | 1.17298 | 0.97309 | direct, strong |
| CU/adverse/4771048 | 284.5005 | 369.2085 | 339.9380 | 283.2715 | 318.5415 | competitor | 0.83330 | 0.93706 | 0.83692 | direct, competitor, special |
| CU/adverse/4614655 | 280.3125 | 348.9995 | 332.6870 | 280.1040 | 307.9375 | competitor | 0.84194 | 0.92561 | 0.84257 | direct, competitor, special |

## Programs and issues

The first two columns of descriptions use the 3.13 generator. Status entries include absent sources, label errors, repeated seed inputs, incorrect replies and exceptions. A suffix @0 means warmup, @1 to @10 a scored pass. A mismatch includes the digest of the observed literal.

| Code | Ordinary | Adverse |
| --- | ---: | ---: |
| A | Editing individual timeline captions and their display priorities | Previewing type sizes across a whole timeline |
| B | Draw two elevation charts at each kilometre mark of a scenic road | Refresh short approach and exit insets at selected junctions |
| C | Progressive reveals of points, samples and labels on full-size charts | Brief hover previews across a grid of miniature charts |
| D | Print mask coverage after brush strokes and spacing changes | Zoomed mask cleanup with scattered pixel corrections |
| E | Plotter proofs with a highlighted tile and a revised stroke order | Hatch density changes on independent plotter tiles |
| F | Check a camera guide before and after moving one keyframe | Check a camera guide while shifting long groups of shots |
| G | Parcel lockers, rolling seven-day occupancy charts for a four-week history | Parcel lockers, short before-and-after checks in audit order |
| H | Back-and-forth cleaning route across simulated floor cost maps | Cleaning route with short turns, pauses and repeated visits |
| I | Revise group seat holds across a day of shuttle departures | Preview and dismiss substitute coaches against fixed bookings |
| J | Import throughput after recalibrating nearby worker counts | Capacity reviews across all worker pools during a storage migration |
| K | Pan across a terrain preview with overlapping cells | Jump between separate bookmarked plots on the same terrain |
| L | Tile counts by glaze for every course of a new mosaic | Tile counts for scattered repairs on a tall mosaic |
| M | Check mounting pads against occupied slots on a display rail | Place a long banner that touches the rail only at its end hooks |
| N | Night shift unit starts on a line filling standard case orders | Night shift unit starts on a line filling small custom orders |
| O | Find two-frame stereo tracks in full tank views | Check short particle tracks in narrow sampling strips |
| P | Preview a map through four animated changes of zoom | Proof atlas sheets at unrelated scales with imported style rules |
| Q | Mean packing seconds per item as handling estimates are revised | Two packaging changes on small pilot orders |
| R | Updating column references across a catalog of saved table views | Checking one saved view after a short set of import corrections |
| S | Bike-share coverage as bicycles move between stations | One map comparison for a proposed corridor closure |
| T | Preview circular sticker cuts while repositioning artwork | Adjust individual print margins on a fine grid of nearby cuts |
| U | Preview a chart polyline while changing zoom | Sweep export tolerances for a jagged chart polyline |
| V | Ink masks for a chart of antialiased registration marks | Ink masks for a scanned stochastic halftone gradient |
| W | Preview print batches after bindery adjustments and machine stops | Compare packing assignments with one inspection station open |
| X | Compare standard roll carts for routes with different height limits | Fit assorted cartons to a mixed fleet of individually measured carts |
| Y | Append small supplier batches to a fresh columnar catalogue | Resume partially filled column files with bulk imports |
| Z | Label printer cache contents at packing batch handoffs | Separate acceptance checks during a rolling printer upgrade |
| AA | Estimate end-of-season water in courtyard cleaning barrels | Review the same season with larger storage tanks |
| AB | Proof ink plates while editing facing pages of a product catalog | Rearrange strips of product cards on crowded press sheets |
| AC | Compare cart sizes across a library&#x27;s daily retrieval queue | Retrieve scattered rush tickets individually from a weekly queue |
| AD | Blank calibration channels in a buffered instrument recording | Blank the same channels in a time-interleaved recording |
| AE | Check a brush stroke against rectangular marks in a raster drawing | Check the same stroke against scattered stipple marks |
| AF | Count stop names that fit on a transit diagram at several clearances | Compare two label clearances after resizing a compact transit diagram |
| AG | Check pick routes during staged warehouse aisle maintenance | Check inspection walks while testing closures at the dispatch gate |
| AH | Place badges above a weekly chart as hourly bars change | Preview badges over a crowded one-day promotion chart |
| AI | Archive a day of conveyor run status sampled once per minute | Archive busy parcel sorter beams sampled once per second |
| AJ | Route carton batches across two lines with a fixed capacity ratio | Route short custom orders with changing line capacities |
| AK | Catch up bin displays at the end of each warehouse dispatch round | Refresh individual displays from a feed with frequent rack snapshots |
| AL | Studio workshop series on a four-week calendar | Five weekly intensive classes in a single calendar month |
| AM | Inspect each cycling palette along its own preview strip | Scrub a contact sheet of cycling palettes together |
| AN | Merge two lanes of standard replenishment totes at one station | Merge one-off orders with different tote contents in every wave |
| AO | Lay out a week of meeting room bookings on a shared time axis | Redraw one demo area with appointments on a half-hour grid |
| AP | Quote alternative carton splits for writing and drawing kits | Check independent custom orders in individual kit quantities |
| AQ | Preview a diagram palette while adjusting grayscale tolerance | Apply mixed export presets to a grayscale reference ramp |
| AR | Update object bounds while dragging groups in a vector poster | Recompute every outline while resizing a whole poster preview |
| AS | Meeting room usage and last booking end by building | Small floor display during campus-wide calendar refreshes |
| AT | Storyboard frames of a drive pin moving a slotted bar | Frame-by-frame inspection of small reversals in a loose linkage |
| AU | Frame advances during 24 fps previews on a 60 Hz display | Short edit previews at 24000/1001 fps on the same display |
| AV | Review grouped product facings on 40-slot shelves | Preview and undo lead promotions on a continuous display |
| AW | Shortlists of packing batches from two belts with local arrival delays | Backlog review after independent reordering on both belts |
| AX | Landscape plan checkpoints and comparisons after undo | Gallery of independent planting bed placements on the same lawn |
| AY | Frame timestamps for a product demo and its shorter edits | Opening frame durations and short filmstrips in a media bin |
| AZ | Format parts catalog pages for three print layouts | Format short index headings and occasional full product cards |
| BA | Preflight a folder of images for responsive web layouts | Check a few photos against custom frames in a collage proof |
| BB | Locate pending thumbnails in album order as the window resizes | Locate scattered favorites from many albums in review order |
| BC | Preview room schedules while revising and reordering conference talks | Compare a range of turnaround times across the entire conference |
| BD | Correct individual throws in an arcade replay | Compare alternate takes of whole segments in a practice session |
| BE | Reflow callouts as captions change beside individual diagrams | Preview section-wide line spacing across many diagram margins |
| BF | Data recorder page use over sustained test stand runs | Data recorder page use during short calibration bursts |
| BG | Revise and reorder gallery image packs within a kiosk storage budget | Re-export every gallery while adjusting the global image quality |
| BH | Revise bookings, travel days and handovers for mobile print desks | Adjust final shifts at a long fair with every print desk open |
| BI | Compare packet heights for a monochrome print job | Reprice small crops while retouching striped artwork |
| BJ | Packing shifts ending at scheduled truck departures | Rolling parcel queue audits with changing lookback periods |
| BK | Viewer requirements as individual drawing paths are edited | Viewer requirements after repeated imports of a complex drawing layer |
| BL | Cut cabinet parts for fit-outs using a common construction standard | Cut short custom cabinet orders with changing sliding-door hardware |
| BM | Preview texture residency as a scene editor allocates buffers | Plan the same texture set for workers with unrelated memory loads |
| BN | Select simulation snapshots under a staged recording policy | Select simulation snapshots with the rate adjusted after each step |
| BO | Find a 20-minute print run between five-minute bookings as orders change | Check successive full proposals for a lightly booked print shift |
| BP | List glyph slots for a batch of convention hall signs | List glyph slots for a pictogram proof sheet across display models |
| BQ | Totes away from the depot on scheduled weekday collection routes | Totes away during a peak fortnight of individual parcel dispatches |
| BR | Largest print runs over 28-day and 30-day planning periods | Daily to fortnightly print runs across a 13-week archive |
| BS | Restyle tiles along a brush stroke in a town map | Restyle the whole town map except its outer border |
| BT | Revise release waves and printer capacity for a four-hour shift | Adjust four isolated events in a full day of label printing |
| BU | RGB565 image error at overview and zoom levels | RGB565 image error for a single grid of separate tiles |
| BV | Update finishing ranks while reviewing passes lap by lap | Reissue a parcel manifest after revisions to a short dock swap plan |
| BW | Explore nearby times for a single meeting | Move two workshop sessions that must use the same room |
| BX | Retouch the edges of strokes in a stencil mask | Adjust a soft shadow that fades below the trim threshold |
| BY | Full nozzle checks on four-channel and six-channel printers | Short printhead maintenance reports with selective retries |
| BZ | Edit article and topic placements in a documentation site | Preview alternative chapter groupings across all guides |
| CA | Show eight hours of packed and diverted counts every two hours | Review short before and after panels for each line stoppage |
| CB | Thumbnail imports with hourly upload bursts and quiet shifts | Thumbnail imports after a processing outage with a large backlog |
| CC | Inspect design files while opening and closing project folders | Preview one project in a large asset library |
| CD | Retiming title fades and holds across a short animation | Touching up opacity with overlapping soft brush strokes |
| CE | Find pickup and delivery times on a circulating factory cart | Route damaged totes through a twice-per-shift exchange stop |
| CF | Staging space after patches to neighboring map tiles | A short proof cycle for compressed masks and a large overview |
| CG | Publish two weeks of departures and stop times for four bus corridors | Reissue a weekend timetable for just one corridor |
| CH | Repositioning striped bands in a plotter stencil | Touching up short scanlines along the right edge of a plot |
| CI | Detail warnings while painting clouds on a monochrome landscape | Detail warnings during a full-image brightness sweep |
| CJ | Reschedule pallet returns and pickups within each hour | Rebook pallet movements across the full depot day |
| CK | Adjust the width of a ribbon over an alignment mark | Drag the shared tip of a curved pointer across the mark |
| CL | Print run color drift under several job tolerances | Calibration strip with a sweep of fine color tolerances |
| CM | Share render slots as an editor moves between editing, review and idle | Rebalance render slots from the active queue counts on every tick |
| CN | Compare vinyl stock and threading options for a sign order | Check measured stock lots for a short rush order |
| CO | Restore atlas zoom after scroll gestures and overview commands | Restore atlas zoom on local tours staying within nearby scales |
| CP | Scroll through overlapping windows of a full-width stitch chart | Proofread every row of a swatch with trailing blanks trimmed |
| CQ | Extra render workers needed as queues and site reports change | Render capacity planning from separate nightly peak snapshots |
| CR | Read a straight printed stripe under four lighting conditions | Follow a wandering stripe across four aligned inspections |
| CS | Check label alignment on production rolls from several print lines | Check feed settings during setup of a new roll stock |
| CT | Calibrate a grayscale diagram encoder across a quality grid | Try a short list of compression presets on a textured thumbnail |
| CU | Revise hourly rainfall map coverage as late gauge reports arrive | Rebuild rainfall map coverage for successive archive days |

### Every exception, warning and exclusion

No issues recorded.

### Record SHA-256

- 3.13 batch 1/1 · 9385c1f4f09e3c11ea44d8ca590a051a37c7ee2e596baaabc3f04919748db40a
- 3.15 batch 1/1 · ccb41a23c6a73a64e02f521c79eede7c3833bb30a72203aa596d9c40cfc504ad
