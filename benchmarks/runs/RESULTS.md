# Runs with one fixed choice

The CPython 3.13 development choice was **BL**. Its source SHA-256 is 16d000e2f601de840039501f57d4187b332f14d08c5aa8c5262a6330c72f6b20.

Each stream contributes its median of eight measured passes after a warmup. Complete costs include construction, all calls and engine release with replies still held. First-reply costs include construction and one call.

All ratios divide the row method by BL. Above one favors BL. GM gives each stream equal weight. Min and max are individual stream ratios. Wins and losses are strict comparisons from BL's perspective before rounding.

Control repeats Whole on development and uses a separate specialist per application on test. The two seeds for an application share code. The selected engine saw development results, so the test streams are the transfer comparison. These local measurements carry no universal guarantee.

## Development on CPython 3.13.18

Darwin arm64. Record SHA-256 b5d50c0a3b5e8ac2f48b7127c987e925fe42fdad557d33f630c4d669da1a3344.

### Complete streams

| Method | Sum ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole | 172.557584 | 24.9038 | 35.3724 | 6.2934 | 283.6116 | 12 | 0 | 0 |
| Basic | 81.757334 | 11.7993 | 4.8860 | 1.5656 | 30.0882 | 12 | 0 | 0 |
| BH | 13.967833 | 2.0159 | 1.8762 | 0.9448 | 3.8762 | 11 | 0 | 1 |
| BI | 12.591335 | 1.8172 | 1.6729 | 1.0928 | 3.4687 | 12 | 0 | 0 |
| BJ | 92.768000 | 13.3884 | 3.0956 | 1.0530 | 40.0711 | 12 | 0 | 0 |
| BK | 8.293980 | 1.1970 | 1.1544 | 0.9401 | 1.4551 | 8 | 0 | 4 |
| BL | 6.928978 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 12 | 0 |
| Control | 165.260522 | 23.8506 | 34.1251 | 6.9374 | 267.3623 | 12 | 0 | 0 |

### Construction through first reply

| Method | Sum ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole | 1.652521 | 1.9376 | 3.2897 | 0.3968 | 22.8523 | 10 | 0 | 2 |
| Basic | 0.728564 | 0.8543 | 0.6930 | 0.3888 | 1.0594 | 2 | 0 | 10 |
| BH | 2.859354 | 3.3527 | 3.0429 | 1.5203 | 5.2500 | 12 | 0 | 0 |
| BI | 1.743605 | 2.0444 | 1.2478 | 0.8121 | 3.3635 | 7 | 0 | 5 |
| BJ | 1.353689 | 1.5872 | 1.2245 | 0.8428 | 2.2379 | 9 | 0 | 3 |
| BK | 1.226416 | 1.4380 | 1.2236 | 0.7918 | 2.2599 | 8 | 0 | 4 |
| BL | 0.852854 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 12 | 0 |
| Control | 1.729876 | 2.0283 | 3.4095 | 0.3759 | 22.6849 | 10 | 0 | 2 |

### Complete stream medians summed by group in ms

| Group | Streams | Whole | Basic | BH | BI | BJ | BK | BL | Control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| long-transients | 2 | 45.240333 | 7.298021 | 2.856417 | 2.486750 | 2.379834 | 1.066188 | 0.877563 | 42.830771 |
| mixed-gaps | 2 | 18.472313 | 3.741333 | 1.838250 | 2.566833 | 3.272145 | 2.074479 | 1.794042 | 20.470896 |
| quick-turns | 2 | 24.632396 | 63.752166 | 6.598479 | 5.064813 | 84.275896 | 3.283417 | 2.725687 | 19.513020 |
| routine-panel | 2 | 32.261229 | 3.745354 | 1.328771 | 1.268313 | 0.941250 | 1.011354 | 0.874021 | 32.959146 |
| settling-levels | 2 | 24.510730 | 3.064354 | 1.172459 | 1.093500 | 1.716021 | 0.764916 | 0.558437 | 23.479333 |
| two-phase | 2 | 27.440583 | 0.156104 | 0.173458 | 0.111125 | 0.182854 | 0.093625 | 0.099229 | 26.007355 |

### Every stream where another method was faster

Each cell lists all strictly faster methods, quickest first. A dash means none.

| Stream | Faster overall | Faster through first reply |
| --- | --- | --- |
| long-transients/346121 | - | Basic, BJ |
| mixed-gaps/346121 | BH | Basic |
| quick-turns/346121 | BK | Control, Whole, Basic |
| routine-panel/346121 | - | Basic, BI |
| settling-levels/346121 | - | Basic, BK, BI |
| two-phase/346121 | BK | Basic, BK, BJ, BI |
| long-transients/680213 | BK | Basic, BI, BJ, BK |
| quick-turns/680213 | - | Control, Whole |
| routine-panel/680213 | - | Basic |
| settling-levels/680213 | - | Basic |
| two-phase/680213 | BK | Basic, BI, BK |

## Development on CPython 3.15.3

Darwin arm64. Record SHA-256 092ca3e74e4e2889c7332e1bf1e94eeb6be77f8baf6f6cf8272c6e84afaefc77.

### Complete streams

| Method | Sum ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole | 289.348750 | 20.3850 | 33.8239 | 5.5352 | 404.4160 | 12 | 0 | 0 |
| Basic | 125.849520 | 8.8663 | 4.6550 | 1.5435 | 14.5199 | 12 | 0 | 0 |
| BH | 25.640563 | 1.8064 | 1.8266 | 1.0622 | 3.2967 | 12 | 0 | 0 |
| BI | 21.088417 | 1.4857 | 1.6268 | 0.7981 | 3.0727 | 10 | 0 | 2 |
| BJ | 151.724166 | 10.6892 | 3.3663 | 1.0082 | 23.5879 | 12 | 0 | 0 |
| BK | 11.657103 | 0.8213 | 0.9663 | 0.6236 | 1.9212 | 5 | 0 | 7 |
| BL | 14.194209 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 12 | 0 |
| Control | 292.847979 | 20.6315 | 33.6007 | 6.0731 | 521.6679 | 12 | 0 | 0 |

### Construction through first reply

| Method | Sum ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole | 2.518647 | 1.3766 | 2.7985 | 0.1788 | 15.4573 | 10 | 0 | 2 |
| Basic | 1.171188 | 0.6401 | 0.6051 | 0.2075 | 1.1185 | 1 | 0 | 11 |
| BH | 4.822939 | 2.6360 | 3.1847 | 0.9153 | 11.0024 | 11 | 0 | 1 |
| BI | 1.787605 | 0.9770 | 1.2138 | 0.7014 | 5.2697 | 7 | 0 | 5 |
| BJ | 1.757980 | 0.9608 | 1.2081 | 0.7838 | 3.3142 | 9 | 0 | 3 |
| BK | 1.839437 | 1.0054 | 1.1012 | 0.5531 | 2.0184 | 6 | 0 | 6 |
| BL | 1.829645 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 12 | 0 |
| Control | 2.724519 | 1.4891 | 3.0246 | 0.2572 | 16.1646 | 10 | 0 | 2 |

### Complete stream medians summed by group in ms

| Group | Streams | Whole | Basic | BH | BI | BJ | BK | BL | Control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| long-transients | 2 | 75.806979 | 15.855854 | 5.871374 | 4.808332 | 5.195416 | 1.651979 | 2.404854 | 73.637062 |
| mixed-gaps | 2 | 24.696333 | 6.113791 | 3.888876 | 6.372751 | 8.171562 | 2.294354 | 2.735730 | 24.658855 |
| quick-turns | 2 | 42.399020 | 90.127437 | 10.841146 | 5.195834 | 131.612417 | 4.801749 | 6.270626 | 38.242396 |
| routine-panel | 2 | 53.316229 | 5.559771 | 2.090895 | 2.057209 | 1.515979 | 1.374103 | 1.074646 | 59.146104 |
| settling-levels | 2 | 54.234771 | 8.022375 | 2.762688 | 2.499208 | 4.919896 | 1.384521 | 1.603563 | 50.604625 |
| two-phase | 2 | 38.895417 | 0.170292 | 0.185584 | 0.155084 | 0.308896 | 0.150396 | 0.104791 | 46.558937 |

### Every stream where another method was faster

Each cell lists all strictly faster methods, quickest first. A dash means none.

| Stream | Faster overall | Faster through first reply |
| --- | --- | --- |
| long-transients/346121 | BK | Basic, BK, BI |
| mixed-gaps/346121 | - | Basic |
| quick-turns/346121 | BK, BI | Whole, Control, Basic, BI, BJ, BK |
| routine-panel/346121 | - | Basic |
| settling-levels/346121 | BK | Basic, BK, BJ, BI |
| two-phase/346121 | BK | Basic, BK, BH, BI |
| long-transients/680213 | BK | Basic |
| mixed-gaps/680213 | BK | Basic |
| quick-turns/680213 | BI, BK | Whole, Control, Basic, BJ, BI, BK |
| routine-panel/680213 | - | Basic, BK |
| two-phase/680213 | - | Basic |

## Test on CPython 3.13.18

Darwin arm64. Record SHA-256 5caa81f0e02c4490d859ad9d2eb26fc7ab8bcb0329f9944beaddb49b8b65952f.

### Complete streams

| Method | Sum ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole | 253.221106 | 18.7577 | 19.5951 | 7.2559 | 50.4229 | 22 | 0 | 0 |
| Basic | 60.996791 | 4.5184 | 3.9916 | 1.8708 | 12.2886 | 22 | 0 | 0 |
| BH | 17.182875 | 1.2728 | 1.3405 | 0.9175 | 1.9572 | 19 | 0 | 3 |
| BI | 16.941167 | 1.2549 | 1.3006 | 0.8203 | 2.0226 | 18 | 0 | 4 |
| BJ | 31.207604 | 2.3117 | 2.1825 | 1.0272 | 6.1295 | 22 | 0 | 0 |
| BK | 13.012582 | 0.9639 | 1.0012 | 0.6644 | 1.2601 | 15 | 0 | 7 |
| BL | 13.499585 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 22 | 0 |
| Control | 5.944248 | 0.4403 | 0.4117 | 0.1846 | 0.7899 | 0 | 0 | 22 |

### Construction through first reply

| Method | Sum ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole | 1.644165 | 3.1883 | 1.5891 | 0.2967 | 8.3325 | 14 | 0 | 8 |
| Basic | 0.416166 | 0.8070 | 0.6780 | 0.3741 | 1.2352 | 2 | 0 | 20 |
| BH | 1.754292 | 3.4019 | 2.0667 | 0.7431 | 7.7299 | 16 | 0 | 6 |
| BI | 0.606522 | 1.1761 | 1.0514 | 0.6412 | 1.8005 | 11 | 1 | 10 |
| BJ | 0.692459 | 1.3428 | 1.0221 | 0.4592 | 1.9450 | 12 | 0 | 10 |
| BK | 0.639312 | 1.2397 | 1.1308 | 0.8570 | 2.3366 | 12 | 0 | 10 |
| BL | 0.515687 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 22 | 0 |
| Control | 0.496893 | 0.9636 | 1.1000 | 0.1375 | 13.0303 | 12 | 0 | 10 |

### Complete stream medians summed by group in ms

| Group | Streams | Whole | Basic | BH | BI | BJ | BK | BL | Control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BQ | 2 | 27.790271 | 3.606874 | 1.377521 | 1.016000 | 1.619063 | 0.838208 | 0.760688 | 0.313979 |
| BR | 2 | 18.732084 | 9.666188 | 2.333480 | 2.172167 | 4.408251 | 1.668854 | 2.510375 | 0.814042 |
| BS | 2 | 28.159292 | 1.477771 | 0.983561 | 0.975541 | 1.121042 | 0.688604 | 0.638188 | 0.315646 |
| BT | 2 | 22.222542 | 6.948708 | 1.805917 | 2.204667 | 3.562438 | 1.237083 | 1.114542 | 0.668875 |
| BU | 2 | 26.854833 | 2.916292 | 1.460000 | 1.672521 | 2.823291 | 1.156333 | 1.412125 | 0.566770 |
| BV | 2 | 10.230562 | 2.728625 | 1.372770 | 1.632770 | 1.448125 | 1.550167 | 1.393166 | 0.710833 |
| BW | 2 | 29.375396 | 4.261875 | 1.823959 | 1.445229 | 2.120437 | 1.217416 | 1.534938 | 0.585750 |
| BX | 2 | 21.295979 | 8.168729 | 1.290375 | 1.419667 | 6.250521 | 1.241521 | 1.101271 | 0.550354 |
| BY | 2 | 23.238626 | 14.208708 | 1.915355 | 1.703791 | 3.832771 | 1.217480 | 1.175188 | 0.296917 |
| BZ | 2 | 26.893209 | 2.617291 | 1.103583 | 0.841416 | 1.356687 | 0.653604 | 0.574458 | 0.107896 |
| CA | 2 | 18.428313 | 4.395730 | 1.716355 | 1.857396 | 2.664979 | 1.543312 | 1.284647 | 1.013188 |

### Every stream where another method was faster

Each cell lists all strictly faster methods, quickest first. A dash means none.

| Stream | Faster overall | Faster through first reply |
| --- | --- | --- |
| BQ/device-power-budget/796553 | Control | Control, Basic, BI, BK, BJ |
| BQ/device-power-budget/503111 | Control | Control, Basic, BI, BK, BJ |
| BR/thermostat-cycles/796553 | Control, BK, BI, BH | Control, Basic, BK |
| BR/thermostat-cycles/503111 | Control, BK, BI, BH | Control, Basic |
| BS/tabbed-lines/796553 | Control, BK | Whole, Basic, BJ, BI, Control, BH, BK |
| BS/tabbed-lines/503111 | Control | Whole, Basic, Control, BI, BJ, BK, BH |
| BT/conveyor-shifts/796553 | Control | Whole, Basic, BJ |
| BT/conveyor-shifts/503111 | Control | Whole, Basic, BJ, BI, BK, BH |
| BU/elevator-stops/796553 | Control, BK | Whole, Basic, BJ, BK, BH, BI |
| BU/elevator-stops/503111 | Control, BK | Whole, Basic, BJ, BI, BK |
| BV/arcade-streaks/796553 | Control | Basic |
| BV/arcade-streaks/503111 | Control, BH | - |
| BW/queue-backlog/796553 | Control, BK, BI | Basic |
| BW/queue-backlog/503111 | Control, BK, BI | Basic |
| BX/label-printer/796553 | Control | Control, Basic |
| BX/label-printer/503111 | Control | Control |
| BY/drum-counter/796553 | Control | Basic, Whole, BJ, BI, BH, BK |
| BY/drum-counter/503111 | Control | Whole, Basic, BJ, BH, BI |
| BZ/irrigation-meter/796553 | Control | Control, Basic |
| BZ/irrigation-meter/503111 | Control | Control, Basic, BI, BK |
| CA/billing-credits/796553 | Control | Basic |
| CA/billing-credits/503111 | Control | Basic |

## Test on CPython 3.15.3

Darwin arm64. Record SHA-256 f2a475c8f9e8ed990a72200575d1d0c284d8bc92e88a95222b6f561ea17c38d9.

### Complete streams

| Method | Sum ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole | 210.690978 | 18.6176 | 19.4205 | 7.6015 | 43.2109 | 22 | 0 | 0 |
| Basic | 65.218436 | 5.7630 | 4.6715 | 2.3846 | 16.1841 | 22 | 0 | 0 |
| BH | 15.730749 | 1.3900 | 1.4343 | 1.0496 | 2.0023 | 22 | 0 | 0 |
| BI | 14.810273 | 1.3087 | 1.3322 | 0.9120 | 2.2530 | 18 | 0 | 4 |
| BJ | 27.002188 | 2.3860 | 2.1981 | 1.0594 | 5.2512 | 22 | 0 | 0 |
| BK | 12.273812 | 1.0846 | 1.0953 | 0.7776 | 1.6544 | 16 | 0 | 6 |
| BL | 11.316752 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 22 | 0 |
| Control | 4.683312 | 0.4138 | 0.3916 | 0.1767 | 0.7348 | 0 | 0 | 22 |

### Construction through first reply

| Method | Sum ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole | 1.325771 | 2.6542 | 1.5296 | 0.3996 | 5.2481 | 14 | 0 | 8 |
| Basic | 0.398393 | 0.7976 | 0.6564 | 0.3739 | 1.2489 | 3 | 0 | 19 |
| BH | 1.820417 | 3.6445 | 2.1326 | 0.6924 | 6.7793 | 16 | 0 | 6 |
| BI | 0.546210 | 1.0935 | 0.9495 | 0.6360 | 1.6533 | 10 | 0 | 12 |
| BJ | 0.626794 | 1.2548 | 1.0096 | 0.5715 | 1.5743 | 12 | 0 | 10 |
| BK | 0.613562 | 1.2284 | 1.1161 | 0.7375 | 2.2097 | 11 | 0 | 11 |
| BL | 0.499500 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 22 | 0 |
| Control | 0.478519 | 0.9580 | 1.1317 | 0.1229 | 21.2173 | 11 | 0 | 11 |

### Complete stream medians summed by group in ms

| Group | Streams | Whole | Basic | BH | BI | BJ | BK | BL | Control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BQ | 2 | 23.690396 | 3.641145 | 1.302584 | 0.850708 | 1.407792 | 0.728937 | 0.671542 | 0.257812 |
| BR | 2 | 16.357291 | 9.444083 | 2.051750 | 1.811063 | 3.636709 | 1.502480 | 1.932187 | 0.654250 |
| BS | 2 | 17.442771 | 1.175583 | 0.741187 | 0.681208 | 0.700584 | 0.531605 | 0.431520 | 0.228166 |
| BT | 2 | 18.170479 | 6.991125 | 1.548458 | 1.911666 | 2.840313 | 1.008958 | 0.867376 | 0.550937 |
| BU | 2 | 21.838334 | 2.837604 | 1.272937 | 1.415229 | 2.341791 | 0.974499 | 1.103771 | 0.428667 |
| BV | 2 | 8.238271 | 2.571791 | 1.143229 | 1.374584 | 1.140230 | 1.311063 | 1.071125 | 0.531062 |
| BW | 2 | 20.891479 | 3.862166 | 1.604458 | 1.140562 | 1.891833 | 1.002291 | 1.197104 | 0.459958 |
| BX | 2 | 16.568750 | 7.338958 | 1.049459 | 1.168959 | 4.730416 | 1.151687 | 0.921583 | 0.324624 |
| BY | 2 | 28.675875 | 20.448895 | 2.428313 | 2.001334 | 4.709771 | 1.997104 | 1.384542 | 0.295251 |
| BZ | 2 | 22.061854 | 2.398417 | 1.005146 | 0.726584 | 1.151604 | 0.636687 | 0.531583 | 0.100708 |
| CA | 2 | 16.755478 | 4.508667 | 1.583229 | 1.728376 | 2.451146 | 1.428500 | 1.204417 | 0.851875 |

### Every stream where another method was faster

Each cell lists all strictly faster methods, quickest first. A dash means none.

| Stream | Faster overall | Faster through first reply |
| --- | --- | --- |
| BQ/device-power-budget/796553 | Control | Control, Basic, BI, BJ, BK |
| BQ/device-power-budget/503111 | Control | Control, Basic, BI, BJ, BK |
| BR/thermostat-cycles/796553 | Control, BK, BI | Control, BI, Basic, BK |
| BR/thermostat-cycles/503111 | Control, BK, BI | Control, Basic |
| BS/tabbed-lines/796553 | Control | BJ, Basic, Whole, BI, Control, BK |
| BS/tabbed-lines/503111 | Control | Basic, Whole, Control, BI, BJ, BK, BH |
| BT/conveyor-shifts/796553 | Control | Basic, Whole, BI, BJ, BH, BK |
| BT/conveyor-shifts/503111 | Control | Basic, Whole, BJ, BI, BK, BH |
| BU/elevator-stops/796553 | Control, BK | Basic, Whole, BJ, BI, BH, BK |
| BU/elevator-stops/503111 | Control, BK | Whole, Basic, BI, BH, BJ, BK |
| BV/arcade-streaks/796553 | Control | - |
| BV/arcade-streaks/503111 | Control | - |
| BW/queue-backlog/796553 | Control, BK, BI | Basic |
| BW/queue-backlog/503111 | Control, BK, BI | Basic |
| BX/label-printer/796553 | Control | Control, Basic |
| BX/label-printer/503111 | Control | Control |
| BY/drum-counter/796553 | Control | Basic, Whole, BJ, BI, BK |
| BY/drum-counter/503111 | Control | Basic, Whole, BI, BJ, BH, BK |
| BZ/irrigation-meter/796553 | Control | Control, Basic, BI |
| BZ/irrigation-meter/503111 | Control | Control, Basic |
| CA/billing-credits/796553 | Control | Basic, Control |
| CA/billing-credits/503111 | Control | Basic |
