# Checked UTF-8 object writers on ordinary dictionaries

The [development choice](CHOICE.md) fixed Joint before the ten streams in [sealed](sealed/README.md) were opened. The [protocol](RESUMPTION.md) classifies the [documents](documents/README.md) and [scale](scale/scale.py) groups as public diagnostics. The first group has five synthetic designs, two seeds each and one author. Each export is measured once as a full stream per pass.

The sum for orjson on the ten additional streams was sensitive to a few long rounds. See the [18-process comparison](repeat/RESULTS.md) for a more stable estimate on freshly decoded objects, warm objects and a complete decode and encode pass. All trials used one arm64 Mac.

Each method gets the same ordinary dictionary per call. Every output is insertion-ordered compact UTF-8 without a final line break. The checked methods accept only exact dictionaries with string keys and scalar string, signed 64-bit integer, boolean or null values. A is the 0.16 implementation. Direct orjson 3.13.0 returns bytes. The configured standard encoder and UltraJSON 5.13.0 include conversion to UTF-8. Libraries support broader data types.

Each run starts with loaded code and a fresh binding. Full includes all replies and writer release. First stops at the first reply. The same inputs may already have been serialized. Complete bytes remain live until the full clock stops. Preparation and checks occur separately. Discard one warmup, take medians of eight balanced observations and sum them. Use only matched streams. Ratios above one favor Joint. Min and max use the individual stream ratios. Best is the fastest compatible general library on each stream.

| Group | CPython | Streams | Records | Fields | Bytes |
|---|---:|---:|---:|---:|---:|
| [sealed](sealed.json) | 3.13.18 | 10 | 2,904 | 60,365 | 1,460,338 |
| [documents](documents.json) | 3.13.18 | 4 | 3,556 | 37,510 | 1,255,127 |
| [scale](scale.json) | 3.13.18 | 24 | 3,394 | 20,578 | 13,576,792 |
| [development](development.json) | 3.13.18 | 37 | 7,426 | 339,645 | 11,411,730 |

No exclusions. Every measured method matched every expected byte.

## Complete streams

| Group | Baseline | N | Baseline µs | Joint µs | Ratio | Wins | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| sealed | orjson | 10 | 1,972.125 | 922.729 | 2.137× | 9 | 0.972× | 7.041× |
| sealed | A | 10 | 1,133.853 | 922.729 | 1.229× | 7 | 0.976× | 1.821× |
| sealed | Best | 10 | 1,972.125 | 922.729 | 2.137× | 9 | 0.972× | 7.041× |
| sealed | json | 10 | 13,488.064 | 922.729 | 14.618× | 10 | 7.778× | 41.537× |
| sealed | ujson | 10 | 6,759.935 | 922.729 | 7.326× | 10 | 5.114× | 11.330× |
| sealed | B | 10 | 1,362.272 | 922.729 | 1.476× | 9 | 0.933× | 2.652× |
| sealed | Reuse | 10 | 1,026.168 | 922.729 | 1.112× | 9 | 0.828× | 1.698× |
| sealed | Strings | 10 | 889.188 | 922.729 | 0.964× | 3 | 0.731× | 1.508× |
| documents | orjson | 4 | 1,349.625 | 609.271 | 2.215× | 4 | 1.147× | 2.432× |
| documents | A | 4 | 689.583 | 609.271 | 1.132× | 4 | 1.019× | 1.522× |
| documents | Best | 4 | 1,349.625 | 609.271 | 2.215× | 4 | 1.147× | 2.432× |
| documents | json | 4 | 8,422.251 | 609.271 | 13.823× | 4 | 11.952× | 19.648× |
| documents | ujson | 4 | 4,842.333 | 609.271 | 7.948× | 4 | 7.094× | 10.730× |
| documents | B | 4 | 1,091.021 | 609.271 | 1.791× | 4 | 1.251× | 1.926× |
| documents | Reuse | 4 | 703.041 | 609.271 | 1.154× | 4 | 1.050× | 1.437× |
| documents | Strings | 4 | 584.792 | 609.271 | 0.960× | 1 | 0.925× | 1.408× |
| scale | orjson | 24 | 3,024.834 | 1,908.667 | 1.585× | 22 | 0.733× | 2.708× |
| scale | A | 24 | 4,101.105 | 1,908.667 | 2.149× | 22 | 0.862× | 6.082× |
| scale | Best | 24 | 3,024.834 | 1,908.667 | 1.585× | 22 | 0.733× | 2.708× |
| scale | json | 24 | 37,945.812 | 1,908.667 | 19.881× | 24 | 6.171× | 62.893× |
| scale | ujson | 24 | 18,575.268 | 1,908.667 | 9.732× | 24 | 2.391× | 43.712× |
| scale | B | 24 | 3,955.521 | 1,908.667 | 2.072× | 24 | 1.031× | 4.987× |
| scale | Reuse | 24 | 2,712.730 | 1,908.667 | 1.421× | 24 | 1.024× | 2.396× |
| scale | Strings | 24 | 2,105.752 | 1,908.667 | 1.103× | 11 | 0.885× | 1.617× |
| development | orjson | 37 | 6,755.543 | 5,434.100 | 1.243× | 30 | 0.883× | 1.789× |
| development | A | 37 | 6,229.187 | 5,434.100 | 1.146× | 22 | 0.946× | 2.912× |
| development | Best | 37 | 6,755.543 | 5,434.100 | 1.243× | 30 | 0.883× | 1.789× |
| development | json | 37 | 60,253.834 | 5,434.100 | 11.088× | 37 | 4.814× | 36.005× |
| development | ujson | 37 | 36,874.732 | 5,434.100 | 6.786× | 37 | 3.369× | 11.956× |
| development | B | 37 | 8,083.710 | 5,434.100 | 1.488× | 29 | 0.420× | 2.145× |
| development | Reuse | 37 | 5,834.751 | 5,434.100 | 1.074× | 32 | 0.969× | 1.694× |
| development | Strings | 37 | 5,445.708 | 5,434.100 | 1.002× | 10 | 0.929× | 1.277× |

## Through the first reply

| Group | Baseline | N | Baseline µs | Joint µs | Ratio | Wins | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| sealed | orjson | 10 | 27.812 | 19.313 | 1.440× | 6 | 0.607× | 7.971× |
| sealed | A | 10 | 17.646 | 19.313 | 0.914× | 5 | 0.690× | 1.159× |
| sealed | Best | 10 | 25.666 | 19.313 | 1.329× | 6 | 0.607× | 4.750× |
| sealed | json | 10 | 119.083 | 19.313 | 6.166× | 10 | 3.046× | 9.221× |
| sealed | ujson | 10 | 73.249 | 19.313 | 3.793× | 10 | 2.234× | 5.438× |
| sealed | B | 10 | 30.063 | 19.313 | 1.557× | 9 | 0.898× | 2.103× |
| sealed | Reuse | 10 | 19.270 | 19.313 | 0.998× | 5 | 0.676× | 1.439× |
| sealed | Strings | 10 | 19.084 | 19.313 | 0.988× | 6 | 0.778× | 1.212× |
| documents | orjson | 4 | 8.896 | 8.292 | 1.073× | 2 | 0.794× | 1.257× |
| documents | A | 4 | 7.667 | 8.292 | 0.925× | 1 | 0.763× | 1.138× |
| documents | Best | 4 | 8.896 | 8.292 | 1.073× | 2 | 0.794× | 1.257× |
| documents | json | 4 | 48.250 | 8.292 | 5.819× | 4 | 4.886× | 7.128× |
| documents | ujson | 4 | 29.916 | 8.292 | 3.608× | 4 | 3.190× | 4.564× |
| documents | B | 4 | 10.438 | 8.292 | 1.259× | 4 | 1.105× | 1.545× |
| documents | Reuse | 4 | 8.062 | 8.292 | 0.972× | 1 | 0.810× | 1.267× |
| documents | Strings | 4 | 8.188 | 8.292 | 0.987× | 1 | 0.810× | 1.138× |
| scale | orjson | 24 | 48.623 | 56.544 | 0.860× | 16 | 0.619× | 1.948× |
| scale | A | 24 | 114.602 | 56.544 | 2.027× | 17 | 0.840× | 5.067× |
| scale | Best | 24 | 48.623 | 56.544 | 0.860× | 16 | 0.619× | 1.948× |
| scale | json | 24 | 1,002.520 | 56.544 | 17.730× | 24 | 4.009× | 50.388× |
| scale | ujson | 24 | 496.791 | 56.544 | 8.786× | 24 | 2.416× | 31.250× |
| scale | B | 24 | 109.436 | 56.544 | 1.935× | 22 | 0.881× | 4.173× |
| scale | Reuse | 24 | 79.895 | 56.544 | 1.413× | 19 | 0.947× | 2.206× |
| scale | Strings | 24 | 61.957 | 56.544 | 1.096× | 9 | 0.760× | 1.500× |
| development | orjson | 37 | 83.666 | 67.749 | 1.235× | 27 | 0.740× | 11.441× |
| development | A | 37 | 74.873 | 67.749 | 1.105× | 20 | 0.500× | 2.426× |
| development | Best | 37 | 81.062 | 67.749 | 1.197× | 27 | 0.740× | 5.197× |
| development | json | 37 | 489.976 | 67.749 | 7.232× | 37 | 4.101× | 19.823× |
| development | ujson | 37 | 314.938 | 67.749 | 4.649× | 37 | 2.940× | 7.850× |
| development | B | 37 | 118.688 | 67.749 | 1.752× | 37 | 1.182× | 2.540× |
| development | Reuse | 37 | 70.582 | 67.749 | 1.042× | 21 | 0.600× | 1.662× |
| development | Strings | 37 | 65.913 | 67.749 | 0.973× | 14 | 0.540× | 1.297× |

## Variation in the ten new streams

Minimum, median and maximum of the eight scored full runs. These ranges show observed variation without assigning a cause.

| Stream | Method | Min µs | Median µs | Max µs |
|---|---:|---:|---:|---:|
| bike-docks/174937 | orjson | 283.958 | 318.875 | 325.792 |
| bike-docks/174937 | A | 180.625 | 182.042 | 207.167 |
| bike-docks/174937 | Joint | 185.292 | 186.438 | 194.208 |
| bike-docks/632473 | orjson | 292.083 | 313.334 | 353.125 |
| bike-docks/632473 | A | 182.333 | 184.062 | 202.583 |
| bike-docks/632473 | Joint | 182.875 | 187.292 | 197.167 |
| cold-chain/174937 | orjson | 61.875 | 62.604 | 138.916 |
| cold-chain/174937 | A | 43.167 | 45.541 | 60.625 |
| cold-chain/174937 | Joint | 43.709 | 44.000 | 49.875 |
| cold-chain/632473 | orjson | 59.917 | 60.625 | 67.208 |
| cold-chain/632473 | A | 42.666 | 42.792 | 43.875 |
| cold-chain/632473 | Joint | 43.042 | 43.208 | 43.417 |
| ledger/174937 | orjson | 99.458 | 465.604 | 10,990.375 |
| ledger/174937 | A | 59.333 | 106.188 | 240.916 |
| ledger/174937 | Joint | 52.208 | 66.126 | 243.500 |
| ledger/632473 | orjson | 81.708 | 86.896 | 93.458 |
| ledger/632473 | A | 52.709 | 53.333 | 54.042 |
| ledger/632473 | Joint | 52.125 | 53.188 | 53.542 |
| locale-pack/174937 | orjson | 94.042 | 131.000 | 375.375 |
| locale-pack/174937 | A | 91.208 | 189.479 | 303.583 |
| locale-pack/174937 | Joint | 83.333 | 134.708 | 382.208 |
| locale-pack/632473 | orjson | 74.000 | 81.625 | 98.375 |
| locale-pack/632473 | A | 77.958 | 83.166 | 97.791 |
| locale-pack/632473 | Joint | 62.042 | 67.458 | 101.375 |
| publication/174937 | orjson | 128.917 | 374.312 | 1,860.959 |
| publication/174937 | A | 99.042 | 173.083 | 796.917 |
| publication/174937 | Joint | 75.167 | 95.062 | 158.834 |
| publication/632473 | orjson | 62.208 | 77.251 | 91.041 |
| publication/632473 | A | 72.375 | 74.166 | 84.709 |
| publication/632473 | Joint | 44.167 | 45.250 | 52.792 |

## Full medians by stream in microseconds

| Group | Stream | json | orjson | ujson | A | B | Reuse | Strings | Joint |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| sealed | bike-docks/174937 | 2,041.396 | 318.875 | 1,170.083 | 182.042 | 191.771 | 187.625 | 176.479 | 186.438 |
| sealed | bike-docks/632473 | 2,117.584 | 313.334 | 1,224.854 | 184.062 | 174.792 | 190.083 | 178.458 | 187.292 |
| sealed | cold-chain/174937 | 613.480 | 62.604 | 356.854 | 45.541 | 54.145 | 45.459 | 41.980 | 44.000 |
| sealed | cold-chain/632473 | 593.667 | 60.625 | 352.708 | 42.792 | 50.230 | 44.396 | 41.083 | 43.208 |
| sealed | ledger/174937 | 2,746.646 | 465.604 | 666.833 | 106.188 | 136.917 | 82.562 | 99.750 | 66.126 |
| sealed | ledger/632473 | 608.333 | 86.896 | 359.791 | 53.333 | 102.228 | 55.292 | 51.521 | 53.188 |
| sealed | locale-pack/174937 | 1,047.792 | 131.000 | 688.958 | 189.479 | 187.083 | 111.479 | 98.416 | 134.708 |
| sealed | locale-pack/632473 | 720.500 | 81.625 | 491.688 | 83.166 | 116.626 | 81.729 | 72.667 | 67.458 |
| sealed | publication/174937 | 2,086.125 | 374.312 | 935.480 | 173.083 | 252.105 | 161.375 | 82.959 | 95.062 |
| sealed | publication/632473 | 912.542 | 77.251 | 512.687 | 74.166 | 96.375 | 66.167 | 45.875 | 45.250 |
| documents | documents-lines | 2,110.938 | 210.562 | 1,152.833 | 142.583 | 134.395 | 144.562 | 101.729 | 107.438 |
| documents | documents-pages | 532.083 | 37.916 | 315.167 | 50.334 | 63.667 | 45.583 | 46.562 | 33.063 |
| documents | documents-passages | 811.146 | 90.438 | 425.646 | 73.042 | 98.041 | 76.334 | 51.916 | 53.105 |
| documents | documents-tables | 4,968.083 | 1,010.708 | 2,948.688 | 423.625 | 794.917 | 436.562 | 384.584 | 415.666 |
| scale | clean-16 | 193.062 | 16.312 | 118.208 | 9.209 | 10.916 | 9.438 | 9.292 | 9.041 |
| scale | clean-2048 | 789.438 | 52.334 | 321.375 | 79.583 | 38.979 | 37.354 | 21.730 | 21.958 |
| scale | clean-256 | 162.500 | 8.625 | 81.521 | 13.146 | 10.187 | 12.062 | 6.604 | 6.854 |
| scale | clean-32 | 206.188 | 15.104 | 122.458 | 10.229 | 11.854 | 10.209 | 9.001 | 9.292 |
| scale | clean-65536 | 5,613.208 | 97.374 | 2,083.729 | 542.854 | 219.521 | 213.855 | 114.896 | 89.250 |
| scale | clean-8 | 201.958 | 29.937 | 126.166 | 9.854 | 11.791 | 11.709 | 10.125 | 11.438 |
| scale | early-2048 | 793.208 | 67.522 | 314.584 | 45.167 | 72.771 | 45.291 | 26.750 | 24.938 |
| scale | early-256 | 164.458 | 9.896 | 83.166 | 10.583 | 15.334 | 10.876 | 8.041 | 8.209 |
| scale | early-65536 | 5,792.708 | 104.292 | 2,103.313 | 284.771 | 460.104 | 265.709 | 142.542 | 142.354 |
| scale | frequent-2048 | 775.500 | 257.500 | 324.209 | 146.750 | 195.417 | 139.562 | 123.958 | 120.687 |
| scale | frequent-256 | 160.438 | 36.312 | 84.855 | 20.542 | 27.959 | 20.375 | 18.229 | 18.230 |
| scale | frequent-65536 | 5,634.458 | 1,657.958 | 2,183.166 | 1,203.083 | 1,479.042 | 1,065.896 | 969.667 | 913.062 |
| scale | frequent-short | 199.708 | 21.959 | 121.125 | 15.375 | 19.146 | 16.500 | 15.062 | 15.104 |
| scale | late-2048 | 773.542 | 41.604 | 310.271 | 78.458 | 68.083 | 38.041 | 23.542 | 21.750 |
| scale | late-256 | 162.605 | 8.708 | 81.438 | 13.354 | 13.667 | 12.708 | 7.479 | 7.562 |
| scale | late-65536 | 5,524.500 | 103.167 | 2,063.896 | 545.458 | 456.709 | 209.521 | 148.062 | 91.584 |
| scale | many-long | 3,319.938 | 90.417 | 1,263.333 | 241.833 | 189.812 | 153.792 | 124.501 | 97.625 |
| scale | many-small | 701.770 | 111.688 | 491.750 | 77.105 | 210.521 | 81.980 | 70.312 | 75.709 |
| scale | mixed-scalars | 650.979 | 84.480 | 504.646 | 54.959 | 118.855 | 57.354 | 52.229 | 55.875 |
| scale | unicode-keys | 245.166 | 19.709 | 190.500 | 17.854 | 24.209 | 18.042 | 16.355 | 16.417 |
| scale | utf8-2048 | 693.896 | 49.708 | 639.125 | 78.188 | 40.041 | 38.291 | 21.563 | 21.625 |
| scale | utf8-256 | 161.938 | 8.875 | 136.458 | 14.354 | 11.417 | 13.354 | 7.563 | 7.896 |
| scale | utf8-65536 | 4,814.625 | 114.834 | 4,671.770 | 571.980 | 230.354 | 214.167 | 142.812 | 106.875 |
| scale | utf8-short | 210.020 | 16.521 | 154.208 | 16.417 | 18.833 | 16.646 | 15.438 | 15.334 |
| development | development/buckets/240179 | 2,423.312 | 681.000 | 1,711.896 | 525.208 | 832.395 | 507.146 | 517.480 | 503.354 |
| development | development/buckets/831577 | 2,458.854 | 673.438 | 1,697.333 | 525.812 | 857.250 | 511.979 | 515.375 | 503.791 |
| development | development/builds/240179 | 237.833 | 25.583 | 147.792 | 19.438 | 27.291 | 20.395 | 19.021 | 20.312 |
| development | development/builds/831577 | 245.771 | 25.438 | 148.792 | 19.521 | 27.000 | 20.208 | 19.041 | 20.083 |
| development | development/inventory/240179 | 1,170.542 | 164.583 | 701.500 | 99.145 | 81.291 | 101.688 | 97.730 | 101.958 |
| development | development/inventory/831577 | 1,178.021 | 164.062 | 696.813 | 98.625 | 86.375 | 102.208 | 97.500 | 101.917 |
| development | development/labels/240179 | 1,034.000 | 176.667 | 864.229 | 188.688 | 325.792 | 191.145 | 178.354 | 183.895 |
| development | development/labels/831577 | 1,032.938 | 177.417 | 850.083 | 188.500 | 328.959 | 191.312 | 178.437 | 183.729 |
| development | development/notes/240179 | 5,070.708 | 159.270 | 1,683.812 | 410.083 | 222.667 | 238.583 | 164.083 | 140.833 |
| development | development/notes/831577 | 5,165.770 | 171.583 | 1,717.146 | 437.667 | 227.333 | 241.062 | 193.770 | 151.688 |
| development | development/station/240179 | 2,224.562 | 343.229 | 1,411.396 | 227.395 | 97.520 | 237.833 | 232.146 | 232.062 |
| development | development/station/831577 | 2,245.999 | 348.063 | 1,402.792 | 227.375 | 97.896 | 232.730 | 231.833 | 229.312 |
| development | project/project-pipeline-samples | 1,962.729 | 222.084 | 1,213.833 | 136.917 | 192.000 | 135.458 | 128.250 | 132.895 |
| development | project/project-request-rounds | 501.375 | 61.584 | 306.354 | 44.688 | 84.459 | 47.146 | 43.354 | 45.666 |
| development | project/project-startup-events | 471.979 | 44.500 | 289.354 | 32.250 | 33.959 | 33.125 | 29.625 | 31.312 |
| development | test/I/event-budget/417839 | 1,497.250 | 141.333 | 891.375 | 132.708 | 279.834 | 128.458 | 127.334 | 130.437 |
| development | test/I/event-budget/933073 | 1,470.521 | 141.562 | 895.500 | 127.958 | 264.791 | 125.625 | 124.188 | 127.708 |
| development | test/J/guide-build-events/417839 | 512.605 | 58.334 | 328.188 | 47.124 | 87.938 | 47.958 | 43.229 | 44.396 |
| development | test/J/guide-build-events/933073 | 525.792 | 57.145 | 334.062 | 46.854 | 87.208 | 48.729 | 43.730 | 45.021 |
| development | test/K/weather-window/417839 | 2,160.938 | 239.438 | 1,444.708 | 201.104 | 331.750 | 190.521 | 178.605 | 183.417 |
| development | test/K/weather-window/933073 | 2,113.062 | 225.771 | 1,425.000 | 190.875 | 332.438 | 187.480 | 174.812 | 181.417 |
| development | test/L/walking-tour-subtitles/417839 | 1,917.688 | 187.646 | 1,518.333 | 257.729 | 189.105 | 254.709 | 222.479 | 212.417 |
| development | test/L/walking-tour-subtitles/933073 | 1,888.896 | 186.292 | 1,517.812 | 256.709 | 193.312 | 247.625 | 219.562 | 210.000 |
| development | test/M/rhythm-leaderboard/417839 | 2,906.062 | 400.229 | 1,896.146 | 274.791 | 578.500 | 281.729 | 272.250 | 290.604 |
| development | test/M/rhythm-leaderboard/933073 | 2,916.541 | 384.646 | 1,907.146 | 269.646 | 563.355 | 273.041 | 267.166 | 276.062 |
| development | test/N/calendar-search/417839 | 507.729 | 72.916 | 324.542 | 40.229 | 72.750 | 41.979 | 38.562 | 41.500 |
| development | test/N/calendar-search/933073 | 509.166 | 73.312 | 320.500 | 40.666 | 74.229 | 41.750 | 38.646 | 40.979 |
| development | test/O/equipment-rounds/417839 | 2,145.688 | 146.021 | 1,365.292 | 181.167 | 300.459 | 174.145 | 154.750 | 145.521 |
| development | test/O/equipment-rounds/933073 | 2,118.396 | 145.687 | 1,370.854 | 177.375 | 301.021 | 172.292 | 149.188 | 146.355 |
| development | test/P/suite-progress/417839 | 899.042 | 91.751 | 600.438 | 76.625 | 95.354 | 78.105 | 71.105 | 74.291 |
| development | test/P/suite-progress/933073 | 873.583 | 81.188 | 569.479 | 75.103 | 93.771 | 75.749 | 70.312 | 72.750 |
| development | test/Q/queue-dashboard/417839 | 2,976.312 | 215.605 | 2,040.146 | 239.688 | 186.896 | 240.938 | 218.208 | 225.042 |
| development | test/Q/queue-dashboard/933073 | 2,987.646 | 219.000 | 2,014.313 | 229.792 | 183.833 | 226.397 | 207.479 | 219.896 |
| development | test/R/material-preview-scene/417839 | 507.458 | 77.292 | 310.771 | 51.104 | 102.959 | 52.000 | 50.708 | 51.938 |
| development | test/R/material-preview-scene/933073 | 498.021 | 77.791 | 310.688 | 50.896 | 102.562 | 51.874 | 50.499 | 51.124 |
| development | test/S/futsal-match-feed/417839 | 449.875 | 47.084 | 320.500 | 40.000 | 69.146 | 40.980 | 38.438 | 40.166 |
| development | test/S/futsal-match-feed/933073 | 447.167 | 47.000 | 325.812 | 39.730 | 70.312 | 40.646 | 38.458 | 40.250 |

## Compilation and loading outside timing

| Group | Method | Build ms | Load ms |
|---|---:|---:|---:|
| sealed | A | 170.880 | 235.698 |
| sealed | B | 198.415 | 225.032 |
| sealed | Reuse | 196.635 | 235.741 |
| sealed | Strings | 207.423 | 230.949 |
| sealed | Joint | 231.834 | 230.643 |
| documents | A | 237.892 | 26.448 |
| documents | B | 238.577 | 21.904 |
| documents | Reuse | 269.968 | 22.377 |
| documents | Strings | 180.849 | 18.550 |
| documents | Joint | 239.070 | 17.317 |
| scale | A | 183.208 | 26.227 |
| scale | B | 162.016 | 24.876 |
| scale | Reuse | 159.909 | 27.488 |
| scale | Strings | 164.429 | 25.485 |
| scale | Joint | 178.342 | 26.803 |
| development | A | 492.669 | 61.532 |
| development | B | 174.857 | 27.646 |
| development | Reuse | 155.541 | 26.483 |
| development | Strings | 174.713 | 24.288 |
| development | Joint | 177.225 | 28.319 |
