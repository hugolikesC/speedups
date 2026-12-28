# Sets with one fixed choice

The CPython 3.13 development choice was **AP**. Its source SHA-256 is 5241adf9b0ef188f73b6936c2d031f76887c752e842ebcba827f027b8622cb65.

Each stream contributes its median of eight measured passes after a warmup. Complete costs include construction, all calls and engine release with replies still held. First-reply costs include construction and one call.

All ratios divide the row method by AP. Above one favors AP. GM gives each stream equal weight. Min and max are individual stream ratios. Wins and losses are strict comparisons from AP's perspective before rounding.

Control repeats Whole on development and uses a separate specialist per application on test. The two seeds for an application share code. The selected engine saw development results, so the test streams are the transfer comparison. These local measurements carry no universal guarantee.

## Development on CPython 3.13.18

Darwin arm64. Record SHA-256 3a2ac7e2593058c2d32b2d0d016d3ff1b831d73c0013e18994827e57dff3a08c.

### Complete streams

| Method | Sum ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole | 754.563229 | 8.4349 | 12.6835 | 0.4505 | 195.5648 | 10 | 0 | 2 |
| Basic | 436.667437 | 4.8813 | 9.5013 | 0.9293 | 38.1962 | 10 | 0 | 2 |
| AN | 430.842666 | 4.8162 | 3.3720 | 1.3859 | 6.0336 | 12 | 0 | 0 |
| AO | 213.562040 | 2.3873 | 2.6125 | 0.8819 | 9.1036 | 10 | 0 | 2 |
| AP | 89.457751 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 12 | 0 |
| AQ | 373.196874 | 4.1718 | 4.6514 | 1.3661 | 14.2478 | 12 | 0 | 0 |
| AR | 118.781626 | 1.3278 | 1.2950 | 0.7345 | 2.8144 | 9 | 0 | 3 |
| Control | 758.459146 | 8.4784 | 12.6660 | 0.4468 | 211.5074 | 10 | 0 | 2 |

### Construction through first reply

| Method | Sum ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole | 16.328356 | 1.6165 | 1.3361 | 0.3767 | 3.9174 | 8 | 0 | 4 |
| Basic | 9.998085 | 0.9898 | 0.9998 | 0.4543 | 1.7197 | 6 | 0 | 6 |
| AN | 31.543247 | 3.1228 | 2.8741 | 1.7724 | 5.4476 | 12 | 0 | 0 |
| AO | 9.431521 | 0.9337 | 0.9074 | 0.6080 | 1.7677 | 4 | 0 | 8 |
| AP | 10.100998 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 12 | 0 |
| AQ | 27.032729 | 2.6762 | 2.8398 | 1.0068 | 6.9951 | 12 | 0 | 0 |
| AR | 14.099771 | 1.3959 | 1.2182 | 0.5518 | 2.8338 | 6 | 0 | 6 |
| Control | 16.457397 | 1.6293 | 1.4338 | 0.3701 | 3.4874 | 8 | 0 | 4 |

### Complete stream medians summed by group in ms

| Group | Streams | Whole | Basic | AN | AO | AP | AQ | AR | Control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| coarse-ratings | 2 | 89.736333 | 65.423646 | 24.330749 | 83.371978 | 9.191042 | 125.564626 | 8.727834 | 86.266062 |
| rank-drift | 2 | 28.149083 | 38.500125 | 3.776105 | 5.411895 | 2.320688 | 9.009916 | 2.070333 | 30.677522 |
| season-shift | 2 | 159.552312 | 163.338937 | 49.075479 | 63.782646 | 15.997480 | 141.257187 | 15.881479 | 149.256438 |
| steady-board | 2 | 116.830500 | 50.285209 | 10.618021 | 6.922333 | 2.949604 | 10.996458 | 4.282229 | 116.726541 |
| urgent-front | 2 | 333.975958 | 65.414603 | 9.251729 | 3.114812 | 1.733729 | 7.652145 | 4.609938 | 349.637042 |
| wide-refresh | 2 | 26.319042 | 53.704916 | 333.790584 | 50.958375 | 57.265208 | 78.716541 | 83.209812 | 25.895542 |

### Every stream where another method was faster

Each cell lists all strictly faster methods, quickest first. A dash means none.

| Stream | Faster overall | Faster through first reply |
| --- | --- | --- |
| coarse-ratings/346121 | AR | AR |
| rank-drift/346121 | AR | AR, AO, Whole |
| season-shift/346121 | AR | AO, AR, Basic, Whole, Control |
| urgent-front/346121 | - | Basic, AO |
| wide-refresh/346121 | Control, Whole, AO, Basic | Control, Whole, AO, Basic, AR |
| rank-drift/680213 | - | AR, AO |
| season-shift/680213 | - | AO, Basic, Control |
| urgent-front/680213 | - | Basic, AO |
| wide-refresh/680213 | Whole, Control, AO, Basic | Whole, Control, AO, Basic, AR |

## Development on CPython 3.15.3

Darwin arm64. Record SHA-256 17c9eef6e09c30d8e1efd7823c827bc359164069efdf2885b9bef9d36a7b5796.

### Complete streams

| Method | Sum ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole | 678.762501 | 8.0366 | 12.8257 | 0.4420 | 255.2946 | 10 | 0 | 2 |
| Basic | 388.813041 | 4.6036 | 9.9474 | 1.0626 | 40.8055 | 12 | 0 | 0 |
| AN | 378.450832 | 4.4809 | 3.5510 | 1.8440 | 6.2036 | 12 | 0 | 0 |
| AO | 173.910562 | 2.0591 | 2.6069 | 0.7596 | 9.6347 | 10 | 0 | 2 |
| AP | 84.459354 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 12 | 0 |
| AQ | 352.232459 | 4.1704 | 5.0764 | 1.5190 | 16.4362 | 12 | 0 | 0 |
| AR | 112.776960 | 1.3353 | 1.3124 | 0.9151 | 2.7235 | 7 | 0 | 5 |
| Control | 678.441791 | 8.0328 | 12.9157 | 0.4570 | 233.3075 | 10 | 0 | 2 |

### Construction through first reply

| Method | Sum ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole | 14.422250 | 1.6639 | 1.4623 | 0.4834 | 3.7396 | 8 | 0 | 4 |
| Basic | 9.734167 | 1.1230 | 1.1306 | 0.4349 | 2.2563 | 8 | 0 | 4 |
| AN | 28.030311 | 3.2338 | 3.1830 | 1.8353 | 6.0669 | 12 | 0 | 0 |
| AO | 8.120249 | 0.9368 | 0.9514 | 0.5824 | 1.7200 | 6 | 0 | 6 |
| AP | 8.667833 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 12 | 0 |
| AQ | 23.528960 | 2.7145 | 2.9495 | 1.3630 | 4.7708 | 12 | 0 | 0 |
| AR | 12.282063 | 1.4170 | 1.2883 | 0.8267 | 2.8067 | 6 | 0 | 6 |
| Control | 14.005292 | 1.6158 | 1.4348 | 0.4775 | 3.5207 | 8 | 0 | 4 |

### Complete stream medians summed by group in ms

| Group | Streams | Whole | Basic | AN | AO | AP | AQ | AR | Control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| coarse-ratings | 2 | 65.372292 | 52.763104 | 18.669687 | 60.722562 | 6.677021 | 106.387687 | 6.527541 | 66.620396 |
| rank-drift | 2 | 14.764126 | 20.909229 | 2.808000 | 3.940375 | 1.484958 | 5.160063 | 1.395438 | 14.771000 |
| season-shift | 2 | 138.033062 | 149.513854 | 41.123416 | 54.238104 | 13.719979 | 131.657396 | 13.542188 | 141.127397 |
| steady-board | 2 | 101.665730 | 45.248708 | 9.727312 | 5.725062 | 2.410083 | 10.122979 | 3.512438 | 103.601812 |
| urgent-front | 2 | 331.338479 | 55.990854 | 8.957812 | 2.509875 | 1.445416 | 7.150666 | 3.916604 | 324.721749 |
| wide-refresh | 2 | 27.588812 | 64.387292 | 297.164604 | 46.774583 | 58.721896 | 91.753667 | 83.882751 | 27.599438 |

### Every stream where another method was faster

Each cell lists all strictly faster methods, quickest first. A dash means none.

| Stream | Faster overall | Faster through first reply |
| --- | --- | --- |
| coarse-ratings/346121 | AR | AR |
| rank-drift/346121 | AR | AR |
| season-shift/346121 | AR | AO, Control, Whole, AR, Basic |
| urgent-front/346121 | - | Basic, AO |
| wide-refresh/346121 | Control, Whole, AO | Whole, Control, AO |
| coarse-ratings/680213 | AR | AR |
| rank-drift/680213 | AR | AR |
| season-shift/680213 | - | AO, Whole, Control, Basic, AR |
| urgent-front/680213 | - | Basic, AO |
| wide-refresh/680213 | Whole, Control, AO | Control, Whole, AO |

## Test on CPython 3.13.18

Darwin arm64. Record SHA-256 c4e2bf66b0ad1c5967f3dae5b9b7c6320e4d1a89a8b744ca7537a06a430e2393.

### Complete streams

| Method | Sum ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole | 1036.051042 | 9.3345 | 21.3260 | 1.8805 | 89.1731 | 22 | 0 | 0 |
| Basic | 745.451292 | 6.7163 | 11.9770 | 0.8341 | 43.3351 | 20 | 0 | 2 |
| AN | 583.621084 | 5.2582 | 3.2165 | 1.3919 | 7.2134 | 22 | 0 | 0 |
| AO | 408.673480 | 3.6820 | 3.3637 | 0.9683 | 9.5936 | 21 | 0 | 1 |
| AP | 110.991980 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 22 | 0 |
| AQ | 666.752835 | 6.0072 | 6.1046 | 2.2169 | 20.3293 | 22 | 0 | 0 |
| AR | 145.442626 | 1.3104 | 1.1648 | 0.7622 | 1.6914 | 17 | 0 | 5 |
| Control | 89.805521 | 0.8091 | 0.7733 | 0.4543 | 1.4623 | 8 | 0 | 14 |

### Construction through first reply

| Method | Sum ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole | 14.535439 | 1.2350 | 1.3003 | 0.8995 | 1.6797 | 18 | 0 | 4 |
| Basic | 9.890105 | 0.8403 | 0.7115 | 0.3692 | 1.4699 | 3 | 0 | 19 |
| AN | 34.038582 | 2.8920 | 3.0858 | 1.7046 | 4.5482 | 22 | 0 | 0 |
| AO | 12.692395 | 1.0784 | 1.1067 | 0.4799 | 1.6761 | 16 | 0 | 6 |
| AP | 11.769877 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 22 | 0 |
| AQ | 39.588626 | 3.3636 | 3.4638 | 2.1788 | 6.5326 | 22 | 0 | 0 |
| AR | 15.246374 | 1.2954 | 1.3328 | 1.0023 | 1.6845 | 22 | 0 | 0 |
| Control | 9.442979 | 0.8023 | 0.7062 | 0.2428 | 2.9914 | 6 | 0 | 16 |

### Complete stream medians summed by group in ms

| Group | Streams | Whole | Basic | AN | AO | AP | AQ | AR | Control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AW | 2 | 77.604147 | 36.244583 | 2.930042 | 3.614604 | 0.891562 | 6.487542 | 1.305792 | 0.502583 |
| AX | 2 | 110.018312 | 78.102791 | 17.768083 | 14.434897 | 2.964313 | 32.469187 | 3.953771 | 3.048229 |
| AY | 2 | 69.731750 | 43.134396 | 11.652187 | 12.616084 | 4.677041 | 12.267105 | 4.942125 | 5.120604 |
| AZ | 2 | 84.425292 | 24.157854 | 4.506417 | 1.295729 | 1.284354 | 4.069313 | 1.374647 | 0.595125 |
| BA | 2 | 206.151500 | 280.239396 | 402.248583 | 232.952042 | 63.483938 | 336.472520 | 99.939375 | 58.133396 |
| BB | 2 | 40.218105 | 17.940708 | 108.180708 | 45.113188 | 20.691562 | 67.959375 | 16.217813 | 9.773583 |
| BC | 2 | 20.863396 | 9.472959 | 2.310354 | 1.763272 | 0.713584 | 3.759895 | 1.002167 | 1.009917 |
| BD | 2 | 81.691166 | 45.613167 | 13.911938 | 56.579980 | 6.329730 | 121.821396 | 4.989291 | 4.030355 |
| BE | 2 | 131.955354 | 102.614063 | 8.103542 | 21.551209 | 5.505333 | 52.082521 | 6.117584 | 3.409625 |
| BF | 2 | 108.495854 | 51.283729 | 4.135625 | 11.252771 | 1.860709 | 13.088438 | 2.732167 | 2.144042 |
| BG | 2 | 104.896167 | 56.647646 | 7.873604 | 7.499708 | 2.589854 | 16.275542 | 2.867895 | 2.038063 |

### Every stream where another method was faster

Each cell lists all strictly faster methods, quickest first. A dash means none.

| Stream | Faster overall | Faster through first reply |
| --- | --- | --- |
| AW/league-table/796553 | Control | Control, Basic |
| AW/league-table/503111 | Control | Control, Basic |
| AX/store-stockouts/796553 | - | Control |
| AX/store-stockouts/503111 | - | Control, Basic |
| AY/transit-delays/796553 | Control | Basic |
| AY/transit-delays/503111 | AR | Basic |
| AZ/hottest-device/796553 | Control, AO | Basic, AO, Control |
| AZ/hottest-device/503111 | Control | Basic, Control, AO |
| BA/dispatch-queue/796553 | - | Control, AO, Whole |
| BA/dispatch-queue/503111 | Control | Control, AO, Whole |
| BB/camera-frames/796553 | Control, AR, Basic | Control, Basic |
| BB/camera-frames/503111 | Control, AR, Basic | Control, Basic |
| BC/quiz-standings/796553 | - | Basic |
| BC/quiz-standings/503111 | - | Basic |
| BD/warehouse-movers/796553 | Control, AR | Control, Basic |
| BD/warehouse-movers/503111 | Control, AR | Basic, Control |
| BE/resource-requests/796553 | Control | Control, AO, Basic, Whole |
| BE/resource-requests/503111 | Control | Control, Basic, AO, Whole |
| BF/video-charts/796553 | - | Basic |
| BF/video-charts/503111 | - | Basic |
| BG/event-ratings/796553 | Control | Control, Basic |
| BG/event-ratings/503111 | Control | Control, Basic |

## Test on CPython 3.15.3

Darwin arm64. Record SHA-256 eacfe77ffc8b73415e65c3a0bf07d257c3bc0747425d5d8f64e878ddca6fe505.

### Complete streams

| Method | Sum ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole | 839.144896 | 10.5446 | 24.8992 | 3.0516 | 96.6009 | 22 | 0 | 0 |
| Basic | 565.303582 | 7.1035 | 13.1130 | 1.4328 | 38.3719 | 22 | 0 | 0 |
| AN | 366.394333 | 4.6040 | 3.6049 | 1.2746 | 8.9392 | 22 | 0 | 0 |
| AO | 288.546855 | 3.6258 | 3.5917 | 1.1478 | 9.8647 | 22 | 0 | 0 |
| AP | 79.580894 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 22 | 0 |
| AQ | 563.589833 | 7.0820 | 7.3907 | 3.3937 | 25.1090 | 22 | 0 | 0 |
| AR | 100.118229 | 1.2581 | 1.3011 | 0.7946 | 1.8247 | 17 | 0 | 5 |
| Control | 62.598334 | 0.7866 | 0.8646 | 0.5302 | 1.7650 | 9 | 0 | 13 |

### Construction through first reply

| Method | Sum ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Whole | 12.689898 | 1.3699 | 1.5387 | 0.8365 | 2.2235 | 18 | 0 | 4 |
| Basic | 7.996123 | 0.8632 | 0.7838 | 0.4318 | 1.1540 | 2 | 0 | 20 |
| AN | 28.712436 | 3.0996 | 3.5838 | 1.4504 | 5.6675 | 22 | 0 | 0 |
| AO | 10.454352 | 1.1286 | 1.2210 | 0.6025 | 2.0546 | 16 | 0 | 6 |
| AP | 9.263331 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 | 22 | 0 |
| AQ | 32.268270 | 3.4834 | 3.9080 | 2.0398 | 5.2718 | 22 | 0 | 0 |
| AR | 12.755541 | 1.3770 | 1.5277 | 0.9454 | 2.1514 | 19 | 0 | 3 |
| Control | 7.471857 | 0.8066 | 0.7842 | 0.3220 | 2.2198 | 6 | 0 | 16 |

### Complete stream medians summed by group in ms

| Group | Streams | Whole | Basic | AN | AO | AP | AQ | AR | Control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AW | 2 | 58.445042 | 23.669979 | 2.453771 | 2.734667 | 0.651416 | 5.248603 | 1.086229 | 0.347396 |
| AX | 2 | 66.355229 | 43.075229 | 8.777083 | 7.464625 | 1.634605 | 17.504729 | 2.241437 | 1.692125 |
| AY | 2 | 41.139541 | 23.472541 | 6.185062 | 6.856438 | 2.145791 | 7.628520 | 2.977583 | 2.577272 |
| AZ | 2 | 49.072854 | 11.751459 | 2.446250 | 0.712874 | 0.606937 | 2.402771 | 0.933938 | 0.375397 |
| BA | 2 | 146.802896 | 193.274458 | 205.183562 | 145.762917 | 47.357917 | 246.498000 | 65.355500 | 34.072145 |
| BB | 2 | 39.969647 | 16.975938 | 105.373146 | 34.894168 | 11.843500 | 68.204354 | 11.111728 | 11.660813 |
| BC | 2 | 20.555145 | 8.572437 | 2.528375 | 1.615333 | 0.581937 | 3.896979 | 1.005667 | 0.992625 |
| BD | 2 | 80.725521 | 44.538001 | 13.847729 | 51.670021 | 5.681480 | 132.489375 | 4.623750 | 3.740813 |
| BE | 2 | 124.678854 | 96.843000 | 7.525729 | 19.198042 | 5.444250 | 49.466938 | 5.717834 | 3.498500 |
| BF | 2 | 111.764042 | 50.849896 | 4.296083 | 10.981291 | 1.720750 | 14.469250 | 2.662458 | 2.173522 |
| BG | 2 | 99.636124 | 52.280645 | 7.777541 | 6.656479 | 1.912312 | 15.780312 | 2.402104 | 1.467729 |

### Every stream where another method was faster

Each cell lists all strictly faster methods, quickest first. A dash means none.

| Stream | Faster overall | Faster through first reply |
| --- | --- | --- |
| AW/league-table/796553 | Control | Control, Basic |
| AW/league-table/503111 | Control | Control, Basic |
| AX/store-stockouts/796553 | - | Control, Basic |
| AX/store-stockouts/503111 | - | Control, Basic |
| AY/transit-delays/796553 | - | Basic |
| AY/transit-delays/503111 | - | Basic |
| AZ/hottest-device/796553 | Control | Basic, AO, Control |
| AZ/hottest-device/503111 | Control | Basic, AO, Control |
| BA/dispatch-queue/796553 | Control | Control, AO, Whole, AR |
| BA/dispatch-queue/503111 | Control | Control, AO, Whole, AR |
| BB/camera-frames/796553 | AR | Control, Basic |
| BB/camera-frames/503111 | Control, AR | Control, Basic |
| BC/quiz-standings/796553 | - | Basic |
| BC/quiz-standings/503111 | - | Basic |
| BD/warehouse-movers/796553 | Control, AR | Control, Basic |
| BD/warehouse-movers/503111 | Control, AR | Control, Basic |
| BE/resource-requests/796553 | Control, AR | Control, AO, Basic, Whole, AR |
| BE/resource-requests/503111 | Control | Control, AO, Basic, Whole |
| BF/video-charts/796553 | - | Basic |
| BF/video-charts/503111 | - | Basic |
| BG/event-ratings/796553 | Control | Control, Basic |
| BG/event-ratings/503111 | Control | Control, Basic |
