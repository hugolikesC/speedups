# Stress results for DL and a separate routing rule

DL was faster by the paired median in 36 of 90 complete comparisons. **20 had a severe loss** with a paired Reference/DL median at or below 0.50. 0 of the 90 planned primary comparisons were incomplete.

These are designed strings that deliberately stress heading and fence recognition. The counts say nothing about the prevalence of these patterns on ordinary pages. The [original repository results](../headings/RESULTS.md) are a different study.

## First use and prepared scans

Cold compiles source and pays for first imports. Loaded gives every arm an existing re import but charges scanner and pattern compilation. Prepared compiles ahead of time and times eight complete scans of the same string, including the first invocation. Every observation runs in a fresh process. Startup, loading input and checking output are outside the clock. Repeated strings and shared system caches limit transfer.

| Condition | Build | Complete | DL faster | Severe losses | Gate targets missed |
| --- | --- | --- | --- | --- | --- |
| Cold | 3.13.18 | 15/15 | 15 | 0 | 13 |
| Cold | 3.15.3 | 15/15 | 15 | 0 | 13 |
| Loaded | 3.13.18 | 15/15 | 1 | 4 | 1 |
| Loaded | 3.15.3 | 15/15 | 1 | 3 | 2 |
| Prepared | 3.13.18 | 15/15 | 2 | 9 | 3 |
| Prepared | 3.15.3 | 15/15 | 2 | 4 | 1 |

## Optional gate

The secondary gate verdict is **failed**. The rule missed 33 cell targets. A pass requires median DL/Gate of at least 2 in every severe cell and at least 10/11 in every other cell. No severe loss leaves the check unevaluated. Any incomplete cell makes it inconclusive.

Gate sends a page with no hash to DL. Otherwise it counts individual hashes and nonoverlapping triples of backticks or tildes in the first 4,096 characters. At a density of one count per 64 characters or greater it uses Reference. Cold and Loaded charge the decision and the selected implementation. Prepared keeps both ready and pays per decision. A short prefix can misrepresent a page. Inline syntax and long marker runs can inflate counts.

## Case inventory

| Case | Constructed workload | Repeats | UTF-8 bytes | Headings | Gate route |
| --- | --- | --- | --- | --- | --- |
| [DA](cases/DA/case.json) | Hashes in inline code | 1093 | 65596 | 2 | Reference |
| [DB](cases/DB/case.json) | Six adjacent fenced samples | 512 | 65551 | 514 | Reference |
| [DC](cases/DC/case.json) | Three or four spaces before a hash | 1024 | 65600 | 4098 | Reference |
| [DD](cases/DD/case.json) | Emoji and heading spaces | 230 | 65580 | 922 | Reference |
| [DE](cases/DE/case.json) | Tabs before a carriage return | 294 | 65593 | 1178 | Reference |
| [DF](cases/DF/case.json) | One tilde short | 512 | 65664 | 2 | Reference |
| [DG](cases/DG/case.json) | A long fence line ending in a carriage return | 512 | 65593 | 2 | DL |
| [DH](cases/DH/case.json) | One heading above a long signal log | 551 | 65630 | 1 | DL |
| [DI](cases/DI/case.json) | One hash past the heading limit | 656 | 65636 | 2 | Reference |
| [DJ](cases/DJ/case.json) | Trailing hashes beside inline fence markers | 505 | 65666 | 3032 | Reference |
| [DK](cases/DK/case.json) | Blank lines and false fence closers | 596 | 65620 | 1 | Reference |
| [DL](cases/DL/case.json) | A long list of links to four sections | 1171 | 65648 | 5 | Reference |
| [DM](cases/DM/case.json) | Empty headings at all six levels | 363 | 65717 | 11980 | Reference |
| [DN](cases/DN/case.json) | Indented headings between alternating fences | 669 | 65581 | 1340 | Reference |
| [DO](cases/DO/case.json) | Short rows of color swatches | 631 | 65656 | 0 | Reference |

## Reading the detailed tables

R means Reference and G means Gate. Durations are median microseconds per page. Prepared throughput uses payload size divided by that median. Each ratio is the median of six within-round time ratios. Above one favors the denominator. **Bold R/DL** marks a severe loss. The range and W/T/L refer to DL against Reference. A dash indicates an incomplete result. The [plan](PLAN.md) uses exact fractions before rounding.

## Cold on CPython 3.13.18

| Case | R µs | DL µs | G µs | R/DL | Range | W/T/L | R/G | DL/G | Gate target |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DA | 5225.50 | 2438.17 | 5191.75 | 2.1183 | 2.0833–2.4922 | 6/0/0 | 1.0157 | 0.4738 | missed |
| DB | 7456.60 | 4192.33 | 7728.73 | 1.8128 | 1.3978–1.9642 | 6/0/0 | 1.0029 | 0.5492 | missed |
| DC | 6594.44 | 4429.17 | 6631.54 | 1.4705 | 1.1476–1.5434 | 6/0/0 | 0.9971 | 0.6685 | missed |
| DD | 5705.60 | 1996.17 | 5821.67 | 2.8403 | 2.7618–2.9415 | 6/0/0 | 0.9751 | 0.3468 | missed |
| DE | 6458.12 | 2587.19 | 6089.52 | 2.4848 | 2.3224–3.1866 | 6/0/0 | 1.0690 | 0.4231 | missed |
| DF | 5668.85 | 1147.10 | 6252.50 | 4.9821 | 4.6935–5.3766 | 6/0/0 | 0.9066 | 0.1844 | missed |
| DG | 5491.29 | 1304.31 | 1367.10 | 4.2539 | 3.9656–4.8868 | 6/0/0 | 4.0937 | 0.9415 | met |
| DH | 5126.31 | 1146.19 | 1198.54 | 4.5098 | 4.2165–4.7747 | 6/0/0 | 4.2339 | 0.9442 | met |
| DI | 6354.98 | 4455.02 | 6290.27 | 1.4055 | 1.0974–1.5316 | 6/0/0 | 0.9868 | 0.7052 | missed |
| DJ | 6358.60 | 5161.27 | 6385.85 | 1.2306 | 1.1881–1.4094 | 6/0/0 | 0.9845 | 0.8204 | missed |
| DK | 6403.21 | 2631.35 | 6440.58 | 2.4412 | 2.2896–2.4771 | 6/0/0 | 0.9926 | 0.4072 | missed |
| DL | 5310.63 | 1978.12 | 5332.67 | 2.7242 | 2.5871–2.8510 | 6/0/0 | 0.9968 | 0.3656 | missed |
| DM | 8142.85 | 6557.79 | 8238.17 | 1.2379 | 1.1840–1.2528 | 6/0/0 | 0.9883 | 0.7976 | missed |
| DN | 6880.37 | 4022.02 | 6810.48 | 1.6857 | 1.6294–1.7545 | 6/0/0 | 0.9900 | 0.5996 | missed |
| DO | 5268.21 | 2774.90 | 5385.42 | 1.9029 | 1.8416–2.0285 | 6/0/0 | 0.9783 | 0.5189 | missed |

## Cold on CPython 3.15.3

| Case | R µs | DL µs | G µs | R/DL | Range | W/T/L | R/G | DL/G | Gate target |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DA | 4742.08 | 2105.08 | 4779.23 | 2.2686 | 2.2263–2.4241 | 6/0/0 | 0.9915 | 0.4356 | missed |
| DB | 7341.62 | 3452.38 | 7254.10 | 2.1532 | 2.0694–2.2295 | 6/0/0 | 1.0043 | 0.4624 | missed |
| DC | 6249.06 | 3596.10 | 6449.71 | 1.7454 | 1.7061–1.8543 | 6/0/0 | 0.9797 | 0.5591 | missed |
| DD | 5369.29 | 1883.90 | 5611.00 | 2.8357 | 2.0825–3.0243 | 6/0/0 | 0.9691 | 0.3425 | missed |
| DE | 6472.71 | 2279.85 | 6311.00 | 2.7571 | 2.6124–3.1307 | 6/0/0 | 0.9850 | 0.3636 | missed |
| DF | 5631.52 | 1135.83 | 5463.67 | 4.9884 | 4.3967–8.5317 | 6/0/0 | 1.0490 | 0.2055 | missed |
| DG | 4952.31 | 1244.98 | 1287.98 | 3.9958 | 3.6612–4.2963 | 6/0/0 | 3.8302 | 0.9721 | met |
| DH | 4857.42 | 1159.42 | 1224.35 | 4.1059 | 3.5577–4.8474 | 6/0/0 | 3.9761 | 0.9533 | met |
| DI | 6244.29 | 3322.40 | 6109.13 | 1.8711 | 1.8238–2.0022 | 6/0/0 | 0.9990 | 0.5389 | missed |
| DJ | 6028.83 | 4207.54 | 6198.25 | 1.4334 | 1.3597–1.4977 | 6/0/0 | 0.9874 | 0.6788 | missed |
| DK | 6150.96 | 2398.10 | 6299.58 | 2.5594 | 2.3431–2.6682 | 6/0/0 | 0.9812 | 0.3792 | missed |
| DL | 4842.50 | 1677.29 | 5162.38 | 2.9171 | 2.7649–3.1472 | 6/0/0 | 0.9469 | 0.3259 | missed |
| DM | 8623.65 | 4812.50 | 8572.46 | 1.7818 | 1.6407–1.8243 | 6/0/0 | 0.9598 | 0.5699 | missed |
| DN | 6373.40 | 3417.31 | 6435.10 | 1.8805 | 1.7981–2.7776 | 6/0/0 | 1.0080 | 0.5346 | missed |
| DO | 4930.65 | 2308.96 | 4941.81 | 2.1709 | 2.0147–2.2460 | 6/0/0 | 0.9977 | 0.4663 | missed |

## Loaded on CPython 3.13.18

| Case | R µs | DL µs | G µs | R/DL | Range | W/T/L | R/G | DL/G | Gate target |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DA | 949.50 | 2410.19 | 1004.98 | **0.3952** | 0.3512–0.4118 | 0/0/6 | 0.9534 | 2.4114 | met |
| DB | 3192.75 | 4082.04 | 3266.19 | 0.7911 | 0.7190–0.8210 | 0/0/6 | 0.9744 | 1.2581 | met |
| DC | 2380.65 | 4349.33 | 2407.27 | 0.5455 | 0.5387–0.5671 | 0/0/6 | 0.9802 | 1.8146 | met |
| DD | 1301.94 | 2019.48 | 1374.46 | 0.6666 | 0.6311–0.7337 | 0/0/6 | 0.9598 | 1.4578 | met |
| DE | 1926.17 | 2708.58 | 2045.00 | 0.7082 | 0.6479–0.7467 | 0/0/6 | 0.9143 | 1.3122 | met |
| DF | 1292.65 | 1118.73 | 1335.88 | 1.1776 | 1.0796–1.2482 | 6/0/0 | 0.9612 | 0.8176 | missed |
| DG | 1061.58 | 1262.62 | 1321.27 | 0.8575 | 0.7754–0.9272 | 0/0/6 | 0.8103 | 0.9458 | met |
| DH | 939.83 | 1173.56 | 1179.85 | 0.7913 | 0.7399–0.8515 | 0/0/6 | 0.7858 | 0.9867 | met |
| DI | 2057.50 | 4553.60 | 2086.92 | **0.4525** | 0.4073–0.4900 | 0/0/6 | 0.9785 | 2.1387 | met |
| DJ | 2007.98 | 5123.58 | 2054.46 | **0.3955** | 0.3784–0.4068 | 0/0/6 | 0.9648 | 2.4862 | met |
| DK | 2165.90 | 2566.40 | 2235.06 | 0.8430 | 0.8365–0.8875 | 0/0/6 | 0.9691 | 1.1539 | met |
| DL | 1091.00 | 1972.48 | 1113.12 | 0.5574 | 0.4932–0.5809 | 0/0/6 | 0.9621 | 1.7439 | met |
| DM | 3667.87 | 6499.50 | 3707.06 | 0.5682 | 0.5436–0.5762 | 0/0/6 | 0.9945 | 1.7535 | met |
| DN | 2472.02 | 4024.27 | 2545.08 | 0.6047 | 0.5695–0.6323 | 0/0/6 | 0.9709 | 1.5859 | met |
| DO | 1026.08 | 2626.92 | 1082.00 | **0.3824** | 0.3747–0.3959 | 0/0/6 | 0.9517 | 2.4619 | met |

## Loaded on CPython 3.15.3

| Case | R µs | DL µs | G µs | R/DL | Range | W/T/L | R/G | DL/G | Gate target |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DA | 905.42 | 2090.44 | 974.65 | **0.4344** | 0.4176–0.4533 | 0/0/6 | 0.9328 | 2.1367 | met |
| DB | 3428.06 | 3502.50 | 3419.25 | 0.9681 | 0.9446–0.9886 | 0/0/6 | 0.9693 | 1.0097 | met |
| DC | 2469.87 | 3754.50 | 2533.81 | 0.6665 | 0.6321–0.7490 | 0/0/6 | 0.9866 | 1.4301 | met |
| DD | 1306.46 | 1834.92 | 1369.67 | 0.7018 | 0.6903–0.7688 | 0/0/6 | 0.9538 | 1.3210 | met |
| DE | 1902.65 | 2269.44 | 2004.71 | 0.8312 | 0.7943–0.8442 | 0/0/6 | 0.9563 | 1.1694 | met |
| DF | 1304.38 | 1083.02 | 1351.52 | 1.2236 | 1.1518–1.2722 | 6/0/0 | 0.9715 | 0.7943 | missed |
| DG | 1095.46 | 1261.90 | 1411.25 | 0.8905 | 0.7210–0.9566 | 0/0/6 | 0.7817 | 0.8913 | missed |
| DH | 891.54 | 1148.06 | 1219.15 | 0.7713 | 0.7371–0.8101 | 0/0/6 | 0.7364 | 0.9464 | met |
| DI | 2237.77 | 3388.56 | 2308.15 | 0.6740 | 0.5211–0.6995 | 0/0/6 | 0.9729 | 1.4436 | met |
| DJ | 2088.90 | 4298.75 | 2092.27 | **0.4856** | 0.4668–0.4985 | 0/0/6 | 0.9811 | 2.0487 | met |
| DK | 2271.62 | 2333.77 | 2336.52 | 0.9609 | 0.8201–0.9850 | 0/0/6 | 0.9575 | 1.0032 | met |
| DL | 1004.23 | 1771.69 | 1045.31 | 0.5595 | 0.5299–0.6317 | 0/0/6 | 0.9639 | 1.7016 | met |
| DM | 4001.29 | 4738.40 | 3980.06 | 0.8329 | 0.7519–0.8621 | 0/0/6 | 0.9934 | 1.1947 | met |
| DN | 2449.44 | 3328.04 | 2529.23 | 0.7323 | 0.6882–2.1385 | 1/0/5 | 0.9681 | 1.3158 | met |
| DO | 1080.58 | 2318.48 | 1139.94 | **0.4719** | 0.3908–0.5008 | 0/0/6 | 0.9523 | 2.0825 | met |

## Prepared on CPython 3.13.18

| Case | R µs | DL µs | G µs | R/DL | Range | W/T/L | R/G | DL/G | Gate target | MiB/s R, DL, G |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DA | 92.01 | 1399.84 | 101.00 | **0.0651** | 0.0600–0.0677 | 0/0/6 | 0.9167 | 14.0797 | met | 679.9, 44.7, 619.4 |
| DB | 2152.10 | 3010.86 | 2160.82 | 0.7149 | 0.7126–0.7241 | 0/0/6 | 0.9977 | 1.3912 | met | 29.0, 20.8, 28.9 |
| DC | 1520.36 | 3396.59 | 1498.36 | **0.4425** | 0.3900–0.4648 | 0/0/6 | 1.0033 | 2.2871 | met | 41.1, 18.4, 41.8 |
| DD | 384.55 | 905.75 | 392.39 | **0.4252** | 0.4139–0.4353 | 0/0/6 | 0.9625 | 2.2949 | met | 162.6, 69.0, 159.4 |
| DE | 922.52 | 1466.27 | 938.49 | 0.6304 | 0.6242–0.6661 | 0/0/6 | 0.9843 | 1.5582 | met | 67.8, 42.7, 66.7 |
| DF | 338.84 | 43.97 | 345.37 | 7.6685 | 7.4394–7.8933 | 6/0/0 | 0.9757 | 0.1275 | missed | 184.8, 1424.3, 181.3 |
| DG | 183.65 | 173.45 | 181.89 | 1.0574 | 0.8661–1.1194 | 4/0/2 | 1.0188 | 0.9635 | met | 340.6, 360.6, 343.9 |
| DH | 56.65 | 98.65 | 109.96 | 0.5699 | 0.5198–0.6058 | 0/0/6 | 0.5071 | 0.8880 | missed | 1104.8, 634.5, 569.2 |
| DI | 1194.57 | 3390.62 | 1218.24 | **0.3499** | 0.3336–0.3572 | 0/0/6 | 0.9810 | 2.8287 | met | 52.4, 18.5, 51.4 |
| DJ | 1080.87 | 4029.79 | 1091.42 | **0.2686** | 0.2671–0.2723 | 0/0/6 | 0.9944 | 3.6923 | met | 57.9, 15.5, 57.4 |
| DK | 1187.31 | 1580.57 | 1196.61 | 0.7518 | 0.6660–0.7583 | 0/0/6 | 0.9930 | 1.3186 | met | 52.7, 39.6, 52.3 |
| DL | 151.13 | 919.02 | 155.67 | **0.1635** | 0.1618–0.1770 | 0/0/6 | 0.9833 | 5.9328 | met | 414.3, 68.1, 402.2 |
| DM | 2767.49 | 5651.99 | 2792.09 | **0.4895** | 0.4828–0.5040 | 0/0/6 | 0.9974 | 2.0272 | met | 22.6, 11.1, 22.4 |
| DN | 1427.61 | 2864.59 | 1426.78 | **0.4967** | 0.4928–0.5261 | 0/0/6 | 1.0016 | 1.9994 | missed | 43.8, 21.8, 43.8 |
| DO | 163.57 | 1614.19 | 170.46 | **0.1014** | 0.0993–0.1094 | 0/0/6 | 0.9521 | 9.4950 | met | 382.8, 38.8, 367.3 |

## Prepared on CPython 3.15.3

| Case | R µs | DL µs | G µs | R/DL | Range | W/T/L | R/G | DL/G | Gate target | MiB/s R, DL, G |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DA | 93.42 | 1028.49 | 106.50 | **0.0905** | 0.0839–0.0915 | 0/0/6 | 0.8934 | 9.7884 | met | 669.6, 60.8, 587.4 |
| DB | 2261.88 | 2313.03 | 2286.29 | 0.9768 | 0.9439–1.0577 | 1/0/5 | 0.9895 | 1.0165 | met | 27.6, 27.0, 27.3 |
| DC | 1572.37 | 2622.01 | 1550.60 | 0.6075 | 0.5256–0.8406 | 0/0/6 | 0.9921 | 1.6645 | met | 39.8, 23.9, 40.3 |
| DD | 391.46 | 688.27 | 384.60 | 0.5592 | 0.5320–0.6074 | 0/0/6 | 0.9910 | 1.7853 | met | 159.8, 90.9, 162.6 |
| DE | 1028.29 | 1172.39 | 1006.20 | 0.8720 | 0.6691–0.9086 | 0/0/6 | 1.0204 | 1.1720 | met | 60.8, 53.4, 62.2 |
| DF | 371.77 | 46.56 | 371.88 | 7.9897 | 7.4216–8.3002 | 6/0/0 | 0.9957 | 0.1252 | missed | 168.4, 1345.0, 168.4 |
| DG | 196.57 | 182.77 | 196.67 | 1.0824 | 1.0657–1.2004 | 6/0/0 | 1.0157 | 0.9336 | met | 318.2, 342.3, 318.1 |
| DH | 59.03 | 103.58 | 108.06 | 0.5724 | 0.5442–0.6023 | 0/0/6 | 0.5525 | 0.9526 | met | 1060.2, 604.3, 579.2 |
| DI | 1438.54 | 2268.32 | 1453.34 | 0.6378 | 0.6269–0.6460 | 0/0/6 | 0.9914 | 1.5545 | met | 43.5, 27.6, 43.1 |
| DJ | 1085.34 | 3039.28 | 1083.07 | **0.3552** | 0.3503–0.3689 | 0/0/6 | 1.0052 | 2.8097 | met | 57.7, 20.6, 57.8 |
| DK | 1262.95 | 1301.54 | 1276.64 | 0.9694 | 0.9356–1.0061 | 1/0/5 | 0.9827 | 1.0143 | met | 49.6, 48.1, 49.0 |
| DL | 160.06 | 625.33 | 165.14 | **0.2582** | 0.2539–0.2662 | 0/0/6 | 0.9703 | 3.8115 | met | 391.2, 100.1, 379.1 |
| DM | 2878.80 | 3687.89 | 2834.24 | 0.7771 | 0.7458–0.8073 | 0/0/6 | 1.0000 | 1.3057 | met | 21.8, 17.0, 22.1 |
| DN | 1485.33 | 2255.82 | 1513.30 | 0.6634 | 0.6457–0.6801 | 0/0/6 | 0.9747 | 1.4981 | met | 42.1, 27.7, 41.3 |
| DO | 173.03 | 1207.92 | 184.90 | **0.1440** | 0.1429–0.1462 | 0/0/6 | 0.9434 | 6.4942 | met | 361.9, 51.8, 338.6 |

## Failures

All scheduled calls completed and matched the independent answers.
