# Compiled ranking on 72 reserved jobs

**Chains met the 1.25× primary target.** The fastest fixed control divided by Chains gave 1.4116× and 1.3777× at 4,096 rows. Each build had to clear the target. The two builds used one Apple Silicon Mac.

[Plan](PLAN.md) · [Development choice](choice.json) · [Schedules](confirmation.json) · [Python 3.13 observations](confirmation313.json) · [Python 3.15 observations](confirmation315.json)

The input and modules were already in memory. Each time covers a single function call including its setup, callbacks and output tuple. No stored answers were used. Startup, imports, generating inputs, checking the returned objects and dropping the result were outside the clock. Python and hardware state could warm. Every output matched by identity and position. These are designed synthetic applications.

Take the median of 16 rounds for each application. The totals below add all 72 medians, equally weighting one job from each application. Smaller times are better. A ratio above 1 favors Chains. Wins, ties and losses compare the selected method against each row using unrounded per-job medians. Hindsight picks a different control where useful, after seeing the times. It has no selection cost.

The fixed controls are Pairs, Passes, Heap, Buckets, Runs, DC. Radix competed with Chains in development and is shown as an additional comparison. It is outside the six-control target.

## Development

The four columns show summed in-memory medians for 27 jobs, in milliseconds. The selection rule takes the product across columns. Dividing each by the corresponding Pairs total leaves the same ordering.

| Method | 3.13 large | 3.13 small | 3.15 large | 3.15 small |
| --- | ---: | ---: | ---: | ---: |
| Pairs | 51.4052 | 0.5752 | 50.6979 | 0.6059 |
| Passes | 40.8486 | 0.5045 | 41.4468 | 0.5208 |
| Heap | 47.6404 | 0.6046 | 48.5089 | 0.6441 |
| Buckets | 25.9986 | 0.4351 | 26.6002 | 0.4452 |
| Runs | 31.6662 | 0.5004 | 30.4922 | 0.4734 |
| DC | 25.1464 | 0.4394 | 25.0654 | 0.4460 |
| Radix | 20.2674 | 0.3468 | 21.2030 | 0.3661 |
| Chains | 19.9647 | 0.3458 | 20.9556 | 0.3614 |

## Work done on the reserved inputs

Secondary callback counts for one pass over all jobs. Each job contributes once. The last column includes every member of each primary tie touching the answer. The untimed work checks used instrumented callbacks.

| Input size | Pairs | DC | Buckets and Runs | Rows in relevant ties |
| ---: | ---: | ---: | ---: | ---: |
| 4,096 | 294,912 | 215,792 | 153,090 | 153,090 |
| 64 | 4,608 | 3,857 | 2,819 | 2,819 |

Chains and Radix both matched the final column exactly in separate checks.

## Confirmation

### 4,096 rows on CPython 3.13.18

Fastest fixed control **Buckets**. Recorded process nice value 12.

| Method | Total ms | Method / Chains | Wins / ties / losses | Worst relative loss for Chains |
| --- | ---: | ---: | ---: | --- |
| Pairs | 129.92577 | 2.69936× | 72 / 0 / 0 | None |
| Passes | 103.78092 | 2.15617× | 70 / 0 / 2 | BT, 1.1263× the time |
| Heap | 114.74960 | 2.38406× | 72 / 0 / 0 | None |
| Buckets | 67.94500 | 1.41164× | 68 / 0 / 4 | BT, 1.0782× the time |
| Runs | 83.34641 | 1.73162× | 71 / 0 / 1 | C, 1.0583× the time |
| DC | 73.79411 | 1.53316× | 59 / 0 / 13 | BG, 1.4061× the time |
| Radix | 48.60473 | 1.00982× | 21 / 0 / 51 | D, 2.2484× the time |
| Chains | 48.13200 | 1 | — | — |
| Hindsight | 58.29396 | 1.21113× | — | — |

Largest absolute delay against Buckets was 0.110562 ms for [BT](../ties/cases/confirmation/BT.py).

### 4,096 rows on CPython 3.15.3

Fastest fixed control **Buckets**. Recorded process nice value 12.

| Method | Total ms | Method / Chains | Wins / ties / losses | Worst relative loss for Chains |
| --- | ---: | ---: | ---: | --- |
| Pairs | 129.89546 | 2.53913× | 72 / 0 / 0 | None |
| Passes | 105.94161 | 2.07089× | 70 / 0 / 2 | BT, 1.1811× the time |
| Heap | 118.85550 | 2.32333× | 72 / 0 / 0 | None |
| Buckets | 70.48002 | 1.37771× | 66 / 0 / 6 | BT, 1.1107× the time |
| Runs | 80.47465 | 1.57308× | 69 / 0 / 3 | C, 1.1499× the time |
| DC | 75.54617 | 1.47674× | 52 / 0 / 20 | BG, 1.8338× the time |
| Radix | 51.92921 | 1.01509× | 21 / 0 / 51 | D, 2.1969× the time |
| Chains | 51.15748 | 1 | — | — |
| Hindsight | 59.21863 | 1.15758× | — | — |

Largest absolute delay against Buckets was 0.169083 ms for [BT](../ties/cases/confirmation/BT.py).

### 64 rows on CPython 3.13.18

Fastest fixed control **Buckets**. Recorded process nice value 12.

| Method | Total ms | Method / Chains | Wins / ties / losses | Worst relative loss for Chains |
| --- | ---: | ---: | ---: | --- |
| Pairs | 1.44225 | 1.95466× | 72 / 0 / 0 | None |
| Passes | 1.26035 | 1.70813× | 70 / 0 / 2 | BL, 1.2135× the time |
| Heap | 1.50669 | 2.04198× | 72 / 0 / 0 | None |
| Buckets | 0.98452 | 1.33430× | 70 / 0 / 2 | BL, 1.0342× the time |
| Runs | 1.16629 | 1.58066× | 72 / 0 / 0 | None |
| DC | 1.00690 | 1.36463× | 70 / 0 / 2 | BL, 1.2938× the time |
| Radix | 0.72806 | 0.98673× | 21 / 1 / 50 | W, 1.4207× the time |
| Chains | 0.73785 | 1 | — | — |
| Hindsight | 0.86171 | 1.16786× | — | — |

Largest absolute delay against Buckets was 0.000646 ms for [BL](../ties/cases/confirmation/BL.py).

### 64 rows on CPython 3.15.3

Fastest fixed control **Buckets**. Recorded process nice value 12.

| Method | Total ms | Method / Chains | Wins / ties / losses | Worst relative loss for Chains |
| --- | ---: | ---: | ---: | --- |
| Pairs | 1.54771 | 2.00854× | 72 / 0 / 0 | None |
| Passes | 1.29811 | 1.68462× | 65 / 0 / 7 | BX, 1.2047× the time |
| Heap | 1.61692 | 2.09836× | 72 / 0 / 0 | None |
| Buckets | 1.01314 | 1.31480× | 70 / 0 / 2 | BX, 1.0291× the time |
| Runs | 1.08585 | 1.40917× | 72 / 0 / 0 | None |
| DC | 1.02704 | 1.33285× | 66 / 0 / 6 | BX, 1.1954× the time |
| Radix | 0.76606 | 0.99416× | 24 / 0 / 48 | CG, 1.4180× the time |
| Chains | 0.77057 | 1 | — | — |
| Hindsight | 0.87223 | 1.13193× | — | — |

Largest absolute delay against Buckets was 0.000458 ms for [BX](../ties/cases/confirmation/BX.py).

## Each application

The fixed order below matches the archived jobs. Timings are medians in microseconds. All denotes a full request. Select a code to inspect the generator and key functions.

### 4,096 rows on 3.13.18

| Code | Request | Pairs | Passes | Heap | Buckets | Runs | DC | Radix | Chains | Application |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| [B](../ties/cases/confirmation/B.py) | 20 | 955.270 | 1081.812 | 850.625 | 402.229 | 209.896 | 123.624 | 108.480 | 135.770 | Book editions by catalogue code |
| [C](../ties/cases/confirmation/C.py) | 409 | 2214.646 | 1773.521 | 1909.021 | 918.417 | 755.271 | 1775.854 | 606.646 | 799.292 | Small theatre performance dates and opening times |
| [D](../ties/cases/confirmation/D.py) | All | 987.542 | 670.083 | 976.583 | 1048.104 | 1015.833 | 673.542 | 144.521 | 324.938 | Upholstery workshop repairs by ticket and urgency |
| [F](../ties/cases/confirmation/F.py) | All | 1507.354 | 1069.792 | 1477.396 | 1097.833 | 1059.833 | 1066.958 | 191.354 | 365.854 | Weather chart readings by minute and station |
| [G](../ties/cases/confirmation/G.py) | 64 | 1223.771 | 976.125 | 465.521 | 834.792 | 674.521 | 237.667 | 440.604 | 189.355 | Album contact sheet by photo session |
| [H](../ties/cases/confirmation/H.py) | 2048 | 726.062 | 839.354 | 1920.728 | 549.167 | 436.666 | 832.292 | 133.125 | 253.333 | Six-aisle conveyor loading order |
| [J](../ties/cases/confirmation/J.py) | 40 | 4485.541 | 4090.750 | 3640.667 | 948.520 | 740.917 | 231.375 | 440.604 | 203.605 | City guide bike rental docks by map code |
| [K](../ties/cases/confirmation/K.py) | All | 559.583 | 567.375 | 558.375 | 934.771 | 746.667 | 556.895 | 233.375 | 218.520 | Bakery oven tickets and pickup slots |
| [L](../ties/cases/confirmation/L.py) | All | 1265.292 | 852.833 | 1261.188 | 1018.833 | 1611.896 | 843.125 | 886.187 | 633.854 | Spare parts by code and bin stock |
| [N](../ties/cases/confirmation/N.py) | 2048 | 1506.687 | 1942.147 | 2663.396 | 897.395 | 1081.853 | 1932.917 | 606.042 | 669.333 | Board game editions by category and title |
| [O](../ties/cases/confirmation/O.py) | All | 1204.333 | 815.833 | 1207.354 | 966.730 | 1555.917 | 815.375 | 871.625 | 598.542 | Gallery artworks by exhibition slot and frame width |
| [Q](../ties/cases/confirmation/Q.py) | All | 524.855 | 371.062 | 525.792 | 694.562 | 1031.417 | 372.875 | 232.834 | 260.396 | Courier waypoints by arrival window |
| [R](../ties/cases/confirmation/R.py) | All | 4220.208 | 3805.000 | 4233.188 | 3988.062 | 4652.020 | 3832.729 | 3880.729 | 3571.250 | Knitting patterns by yarn size and required metres |
| [S](../ties/cases/confirmation/S.py) | 20 | 1266.396 | 891.812 | 410.500 | 509.375 | 711.667 | 176.104 | 367.438 | 172.208 | Music practice takes by session and missed beats |
| [U](../ties/cases/confirmation/U.py) | All | 1598.479 | 1382.000 | 1586.729 | 1417.708 | 1968.771 | 1390.854 | 786.500 | 916.396 | Walking path sign panels by post and destination |
| [V](../ties/cases/confirmation/V.py) | 1 | 1819.250 | 1489.688 | 920.145 | 486.228 | 661.333 | 131.875 | 156.375 | 157.854 | Embroidery kit offers for a craft marketplace feature |
| [W](../ties/cases/confirmation/W.py) | All | 894.250 | 451.500 | 900.125 | 509.354 | 720.105 | 449.854 | 249.750 | 363.146 | Weekly cinema showtimes by screening day and start time |
| [Y](../ties/cases/confirmation/Y.py) | 20 | 993.083 | 571.354 | 369.583 | 220.000 | 441.188 | 169.292 | 116.834 | 229.230 | Factory tool calibration queue by week and fixture |
| [Z](../ties/cases/confirmation/Z.py) | 409 | 4638.501 | 4140.021 | 4403.604 | 654.250 | 988.145 | 4147.208 | 893.208 | 561.750 | Conference talks by room and in-person demand |
| [AA](../ties/cases/confirmation/AA.py) | All | 1175.771 | 653.062 | 1175.354 | 546.000 | 955.708 | 651.875 | 250.896 | 391.542 | Orchard deliveries by crate size and arrival slot |
| [AC](../ties/cases/confirmation/AC.py) | All | 1836.250 | 1363.875 | 1836.604 | 1372.812 | 1608.124 | 1357.604 | 1381.167 | 1392.604 | Weekday recycling pickups by collection site |
| [AD](../ties/cases/confirmation/AD.py) | 64 | 2044.208 | 1538.583 | 1403.542 | 496.875 | 723.396 | 484.125 | 390.562 | 458.146 | Garden seed packet restocking by display season |
| [AF](../ties/cases/confirmation/AF.py) | All | 3813.479 | 3411.896 | 3776.979 | 3402.834 | 3613.166 | 3384.749 | 3081.625 | 3225.854 | 3D print queue by filament and estimated duration |
| [AG](../ties/cases/confirmation/AG.py) | 40 | 2258.166 | 1681.542 | 1292.083 | 337.000 | 561.479 | 300.646 | 243.396 | 332.938 | Vintage camera listings by condition and model |
| [AH](../ties/cases/confirmation/AH.py) | 1 | 4873.833 | 4579.355 | 3785.291 | 1015.646 | 856.646 | 136.313 | 167.229 | 157.772 | First Markdown diagnostic by file and line |
| [AJ](../ties/cases/confirmation/AJ.py) | 64 | 1216.312 | 940.438 | 486.709 | 825.917 | 682.417 | 252.521 | 435.417 | 193.125 | Museum ceramics stocktake by accession and shelf |
| [AK](../ties/cases/confirmation/AK.py) | 2048 | 1725.417 | 1622.958 | 2455.979 | 923.938 | 826.625 | 1616.250 | 169.208 | 367.375 | Relay heat seeding by qualifying time and club |
| [AL](../ties/cases/confirmation/AL.py) | All | 1103.479 | 1174.062 | 1104.729 | 962.500 | 808.250 | 1175.917 | 282.146 | 276.438 | Textbook chapter entries by code and print length |
| [AN](../ties/cases/confirmation/AN.py) | All | 3778.688 | 3557.104 | 3785.021 | 1428.312 | 1419.001 | 3535.896 | 504.500 | 679.542 | Retail returns by ticket and receipt line |
| [AO](../ties/cases/confirmation/AO.py) | All | 1326.583 | 1052.771 | 1326.021 | 1100.896 | 1080.604 | 1045.104 | 197.105 | 369.000 | Solar panel readings by site and panel tag |
| [AP](../ties/cases/confirmation/AP.py) | 20 | 996.333 | 838.187 | 376.959 | 640.292 | 524.230 | 169.730 | 110.958 | 142.688 | Farm stand pickup bins by ticket and product |
| [AR](../ties/cases/confirmation/AR.py) | All | 464.479 | 735.250 | 459.979 | 816.646 | 696.729 | 732.375 | 159.417 | 276.688 | Bus frequency changes by effective minute and route |
| [AS](../ties/cases/confirmation/AS.py) | 40 | 2238.334 | 1883.667 | 1379.521 | 1270.417 | 1514.750 | 851.854 | 923.209 | 894.542 | Art fair stall directory by zone and display name |
| [AT](../ties/cases/confirmation/AT.py) | All | 2253.416 | 1804.625 | 2241.479 | 1511.021 | 1783.146 | 1791.812 | 1010.188 | 1131.625 | Volunteer shift timetable by reporting point |
| [AV](../ties/cases/confirmation/AV.py) | 20 | 3885.584 | 3474.791 | 3204.792 | 2242.979 | 2458.438 | 1981.375 | 1886.667 | 1987.896 | Observatory images by night and star width |
| [AW](../ties/cases/confirmation/AW.py) | 409 | 1741.562 | 1346.458 | 1514.708 | 979.958 | 1201.146 | 1342.854 | 809.375 | 923.292 | Door-to-door furniture dispatch by release time and route |
| [AY](../ties/cases/confirmation/AY.py) | 1 | 1720.458 | 1142.521 | 861.437 | 761.021 | 912.771 | 569.271 | 481.875 | 535.729 | Bowling season leader with a playoff tiebreak |
| [AZ](../ties/cases/confirmation/AZ.py) | All | 984.875 | 606.542 | 992.646 | 703.333 | 879.604 | 608.354 | 204.979 | 379.729 | Coastal buoy wave heights by tide cycle |
| [BA](../ties/cases/confirmation/BA.py) | 64 | 3873.000 | 3611.562 | 3443.876 | 2290.938 | 2383.979 | 2103.896 | 2008.604 | 2047.917 | Freight rail consignments by shipper and gross mass |
| [BC](../ties/cases/confirmation/BC.py) | All | 1014.145 | 638.333 | 1004.792 | 757.875 | 1007.812 | 639.583 | 260.917 | 401.188 | Local camping gear search by pickup time and weight |
| [BD](../ties/cases/confirmation/BD.py) | All | 3931.562 | 3646.916 | 3903.271 | 3655.376 | 3954.875 | 3644.896 | 3452.916 | 3495.646 | Aquarium display cards by tank and rotation slot |
| [BE](../ties/cases/confirmation/BE.py) | 1 | 1931.417 | 1624.938 | 1020.667 | 208.833 | 476.688 | 135.147 | 108.771 | 144.771 | Seaside gift shop search highlight |
| [BG](../ties/cases/confirmation/BG.py) | 64 | 945.562 | 658.979 | 583.812 | 204.833 | 216.000 | 139.604 | 124.271 | 196.292 | Road repair inspections by district and open defects |
| [BH](../ties/cases/confirmation/BH.py) | 2048 | 1218.708 | 822.854 | 2063.375 | 356.041 | 879.667 | 824.250 | 720.646 | 226.708 | Bicycle chainring lots by model and tooth count |
| [BI](../ties/cases/confirmation/BI.py) | All | 1481.271 | 1117.771 | 1487.334 | 713.771 | 1390.667 | 1118.146 | 1067.188 | 557.333 | Archive files by compound suffix and extraction size |
| [BK](../ties/cases/confirmation/BK.py) | All | 1347.479 | 861.437 | 1340.062 | 502.688 | 1194.875 | 855.667 | 852.146 | 345.084 | Offline map tile inventory by zoom sheet and row |
| [BL](../ties/cases/confirmation/BL.py) | All | 1822.771 | 1412.999 | 1827.376 | 1110.667 | 1678.646 | 1417.833 | 989.458 | 1046.812 | Birdwatching reports by walk and bird name |
| [BN](../ties/cases/confirmation/BN.py) | 409 | 1385.812 | 886.438 | 975.083 | 269.812 | 749.188 | 900.146 | 600.792 | 141.021 | Weekend market stall reservations by unloading time |
| [BO](../ties/cases/confirmation/BO.py) | All | 1348.542 | 735.417 | 1354.896 | 787.500 | 1040.499 | 730.417 | 476.208 | 610.396 | Help articles by weekly readership in one section |
| [BP](../ties/cases/confirmation/BP.py) | 40 | 1053.938 | 462.979 | 402.625 | 535.313 | 776.895 | 356.791 | 207.146 | 260.750 | Orchestra rehearsal rooms for one start time |
| [BR](../ties/cases/confirmation/BR.py) | All | 1143.833 | 527.250 | 1143.333 | 598.396 | 832.146 | 523.271 | 268.146 | 410.541 | Single-hall motor show booth directory |
| [BS](../ties/cases/confirmation/BS.py) | 20 | 848.708 | 388.646 | 357.166 | 471.312 | 686.750 | 319.938 | 201.312 | 251.730 | Board game bronze badges by unlock round |
| [BT](../ties/cases/confirmation/BT.py) | 409 | 1872.438 | 1353.729 | 1657.417 | 1414.125 | 1661.124 | 1344.854 | 1405.522 | 1524.688 | Cabinet rail cuts at one saw setting |
| [BV](../ties/cases/confirmation/BV.py) | 1 | 919.854 | 434.688 | 338.083 | 290.959 | 514.042 | 308.666 | 206.812 | 240.521 | Hiking pack availability after a shared restock |
| [BW](../ties/cases/confirmation/BW.py) | All | 3985.459 | 3355.459 | 3973.875 | 3420.896 | 3656.146 | 3366.146 | 3083.104 | 3242.312 | Paper mill reel scanner logs |
| [BX](../ties/cases/confirmation/BX.py) | 64 | 1493.375 | 993.812 | 925.875 | 1071.167 | 1290.917 | 870.187 | 1018.730 | 777.292 | Print shop paper sizes for a single stock run |
| [BZ](../ties/cases/confirmation/BZ.py) | 409 | 1153.312 | 738.500 | 936.062 | 358.146 | 702.292 | 740.542 | 569.000 | 263.792 | Desk lamp finishes by colour code and arm length |
| [CA](../ties/cases/confirmation/CA.py) | All | 1026.583 | 702.562 | 1022.417 | 602.458 | 1172.167 | 701.396 | 246.417 | 335.958 | Trainset maintenance cards by scheduled start |
| [CB](../ties/cases/confirmation/CB.py) | 1 | 1187.812 | 1107.750 | 846.417 | 228.708 | 204.417 | 125.875 | 105.583 | 135.125 | First marine cargo lot by berth and commodity |
| [CD](../ties/cases/confirmation/CD.py) | 64 | 1094.667 | 837.500 | 469.812 | 331.917 | 563.500 | 249.021 | 136.125 | 187.562 | Cartoon shot review queue |
| [CE](../ties/cases/confirmation/CE.py) | 2048 | 4157.480 | 3753.584 | 5052.583 | 2000.729 | 2482.354 | 3740.958 | 2262.729 | 1871.812 | Warehouse bin adjustments by product and unit change |
| [CG](../ties/cases/confirmation/CG.py) | 40 | 1044.250 | 680.479 | 411.250 | 317.562 | 547.750 | 210.604 | 132.438 | 164.312 | Campaign level unlocks across four routes |
| [CH](../ties/cases/confirmation/CH.py) | All | 872.646 | 750.646 | 882.750 | 722.688 | 1010.583 | 754.020 | 464.021 | 537.270 | Library book holds by active waiting time |
| [CI](../ties/cases/confirmation/CI.py) | All | 1076.624 | 652.000 | 1055.750 | 635.667 | 1248.875 | 652.083 | 258.604 | 351.562 | Short-term weather summaries by station and forecast hour |
| [CK](../ties/cases/confirmation/CK.py) | 2048 | 2558.709 | 2024.833 | 3237.896 | 1496.417 | 1859.188 | 1996.292 | 1511.271 | 1326.563 | Wholesale tea blend sell sheet |
| [CL](../ties/cases/confirmation/CL.py) | All | 1207.938 | 546.000 | 1213.542 | 610.396 | 922.708 | 542.042 | 236.292 | 407.229 | Ski lift queues by estimate source and wait time |
| [CM](../ties/cases/confirmation/CM.py) | 40 | 4332.333 | 3757.771 | 3591.084 | 234.750 | 338.354 | 252.542 | 170.208 | 213.125 | Print spool priority and pickup deadlines |
| [CO](../ties/cases/confirmation/CO.py) | All | 1285.063 | 736.396 | 1292.917 | 652.042 | 1065.167 | 751.917 | 598.667 | 442.791 | Public garden path sign print runs |
| [CP](../ties/cases/confirmation/CP.py) | 20 | 1503.042 | 850.458 | 655.395 | 221.604 | 369.833 | 193.729 | 149.125 | 226.854 | Toy train sets by car count and coupled length |
| [CQ](../ties/cases/confirmation/CQ.py) | 409 | 1160.124 | 595.917 | 826.125 | 490.375 | 655.271 | 608.833 | 208.000 | 321.312 | Walking race checkpoint standings |
| [CS](../ties/cases/confirmation/CS.py) | 1 | 1314.563 | 686.875 | 376.125 | 290.312 | 591.375 | 300.812 | 195.938 | 238.270 | Choosing a textile roll by usable width |
| [CT](../ties/cases/confirmation/CT.py) | All | 1304.417 | 635.688 | 1336.208 | 656.000 | 1051.521 | 624.958 | 271.479 | 446.312 | Stage scenery loading by wave and cart |

### 4,096 rows on 3.15.3

| Code | Request | Pairs | Passes | Heap | Buckets | Runs | DC | Radix | Chains | Application |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| [B](../ties/cases/confirmation/B.py) | 20 | 1011.167 | 1119.042 | 945.083 | 422.584 | 215.855 | 110.166 | 117.313 | 157.750 | Book editions by catalogue code |
| [C](../ties/cases/confirmation/C.py) | 409 | 2200.459 | 1800.188 | 1995.521 | 959.396 | 786.396 | 1805.167 | 668.000 | 904.292 | Small theatre performance dates and opening times |
| [D](../ties/cases/confirmation/D.py) | All | 988.438 | 683.312 | 977.605 | 1016.854 | 866.938 | 683.958 | 151.104 | 331.959 | Upholstery workshop repairs by ticket and urgency |
| [F](../ties/cases/confirmation/F.py) | All | 1562.729 | 1139.771 | 1560.750 | 1115.396 | 972.271 | 1137.479 | 224.105 | 397.353 | Weather chart readings by minute and station |
| [G](../ties/cases/confirmation/G.py) | 64 | 1186.896 | 992.583 | 516.896 | 883.854 | 695.875 | 241.208 | 487.228 | 206.083 | Album contact sheet by photo session |
| [H](../ties/cases/confirmation/H.py) | 2048 | 696.500 | 833.438 | 2239.458 | 536.500 | 361.438 | 832.062 | 143.292 | 264.541 | Six-aisle conveyor loading order |
| [J](../ties/cases/confirmation/J.py) | 40 | 4315.250 | 3994.959 | 3599.250 | 870.063 | 698.417 | 214.188 | 442.521 | 194.750 | City guide bike rental docks by map code |
| [K](../ties/cases/confirmation/K.py) | All | 503.271 | 541.708 | 501.042 | 850.667 | 575.187 | 540.000 | 249.375 | 223.104 | Bakery oven tickets and pickup slots |
| [L](../ties/cases/confirmation/L.py) | All | 1151.000 | 829.667 | 1154.084 | 946.250 | 1339.812 | 829.229 | 949.333 | 670.187 | Spare parts by code and bin stock |
| [N](../ties/cases/confirmation/N.py) | 2048 | 1469.688 | 1944.667 | 2878.896 | 889.438 | 948.458 | 1941.000 | 610.333 | 669.417 | Board game editions by category and title |
| [O](../ties/cases/confirmation/O.py) | All | 1164.000 | 834.854 | 1157.272 | 943.688 | 1352.062 | 834.521 | 954.771 | 678.833 | Gallery artworks by exhibition slot and frame width |
| [Q](../ties/cases/confirmation/Q.py) | All | 505.729 | 391.771 | 508.271 | 661.625 | 830.500 | 393.688 | 253.000 | 289.917 | Courier waypoints by arrival window |
| [R](../ties/cases/confirmation/R.py) | All | 4275.188 | 3959.271 | 4253.312 | 4133.188 | 4614.375 | 3987.167 | 4124.104 | 3797.500 | Knitting patterns by yarn size and required metres |
| [S](../ties/cases/confirmation/S.py) | 20 | 1208.000 | 894.667 | 450.416 | 538.958 | 709.395 | 181.771 | 392.312 | 182.271 | Music practice takes by session and missed beats |
| [U](../ties/cases/confirmation/U.py) | All | 1664.916 | 1470.688 | 1656.479 | 1484.896 | 1909.708 | 1475.167 | 894.688 | 1014.521 | Walking path sign panels by post and destination |
| [V](../ties/cases/confirmation/V.py) | 1 | 1753.104 | 1461.417 | 932.562 | 524.708 | 674.708 | 143.938 | 169.375 | 167.437 | Embroidery kit offers for a craft marketplace feature |
| [W](../ties/cases/confirmation/W.py) | All | 901.042 | 489.500 | 897.354 | 562.729 | 698.167 | 485.375 | 297.375 | 396.396 | Weekly cinema showtimes by screening day and start time |
| [Y](../ties/cases/confirmation/Y.py) | 20 | 931.458 | 589.750 | 418.063 | 245.833 | 441.042 | 162.312 | 128.604 | 261.541 | Factory tool calibration queue by week and fixture |
| [Z](../ties/cases/confirmation/Z.py) | 409 | 4725.458 | 4264.874 | 4513.396 | 713.312 | 994.938 | 4286.083 | 959.062 | 584.000 | Conference talks by room and in-person demand |
| [AA](../ties/cases/confirmation/AA.py) | All | 1119.625 | 658.895 | 1098.250 | 586.792 | 911.562 | 667.167 | 265.917 | 409.438 | Orchard deliveries by crate size and arrival slot |
| [AC](../ties/cases/confirmation/AC.py) | All | 1906.646 | 1433.854 | 1890.542 | 1469.167 | 1618.500 | 1427.125 | 1511.062 | 1538.583 | Weekday recycling pickups by collection site |
| [AD](../ties/cases/confirmation/AD.py) | 64 | 2030.958 | 1553.021 | 1434.792 | 526.604 | 717.917 | 471.750 | 402.084 | 484.000 | Garden seed packet restocking by display season |
| [AF](../ties/cases/confirmation/AF.py) | All | 3992.688 | 3604.625 | 3878.958 | 3639.646 | 3823.438 | 3577.084 | 3305.979 | 3447.292 | 3D print queue by filament and estimated duration |
| [AG](../ties/cases/confirmation/AG.py) | 40 | 2137.958 | 1670.353 | 1308.501 | 346.604 | 534.917 | 276.521 | 250.000 | 348.666 | Vintage camera listings by condition and model |
| [AH](../ties/cases/confirmation/AH.py) | 1 | 4687.396 | 4460.083 | 3741.812 | 1008.355 | 835.938 | 145.125 | 168.687 | 168.479 | First Markdown diagnostic by file and line |
| [AJ](../ties/cases/confirmation/AJ.py) | 64 | 1160.874 | 947.542 | 526.438 | 872.667 | 697.146 | 249.375 | 480.959 | 208.271 | Museum ceramics stocktake by accession and shelf |
| [AK](../ties/cases/confirmation/AK.py) | 2048 | 1740.729 | 1696.833 | 2785.500 | 932.792 | 771.937 | 1690.688 | 181.625 | 388.688 | Relay heat seeding by qualifying time and club |
| [AL](../ties/cases/confirmation/AL.py) | All | 1032.417 | 1136.729 | 1034.229 | 927.875 | 649.625 | 1139.292 | 303.354 | 286.729 | Textbook chapter entries by code and print length |
| [AN](../ties/cases/confirmation/AN.py) | All | 3979.125 | 3656.229 | 3970.251 | 1432.104 | 1300.187 | 3654.938 | 530.104 | 710.063 | Retail returns by ticket and receipt line |
| [AO](../ties/cases/confirmation/AO.py) | All | 1329.458 | 1060.438 | 1336.625 | 1062.250 | 940.979 | 1061.042 | 200.875 | 374.334 | Solar panel readings by site and panel tag |
| [AP](../ties/cases/confirmation/AP.py) | 20 | 977.292 | 851.896 | 421.729 | 674.208 | 537.333 | 149.417 | 116.979 | 165.917 | Farm stand pickup bins by ticket and product |
| [AR](../ties/cases/confirmation/AR.py) | All | 419.125 | 745.083 | 418.812 | 763.271 | 523.917 | 741.708 | 164.750 | 285.229 | Bus frequency changes by effective minute and route |
| [AS](../ties/cases/confirmation/AS.py) | 40 | 2163.875 | 1841.063 | 1391.229 | 1279.063 | 1438.771 | 846.770 | 928.187 | 946.021 | Art fair stall directory by zone and display name |
| [AT](../ties/cases/confirmation/AT.py) | All | 2189.542 | 1742.833 | 2173.562 | 1458.646 | 1614.417 | 1742.000 | 926.750 | 1099.438 | Volunteer shift timetable by reporting point |
| [AV](../ties/cases/confirmation/AV.py) | 20 | 4076.938 | 3662.979 | 3436.625 | 2391.229 | 2537.750 | 2062.375 | 2000.083 | 2159.729 | Observatory images by night and star width |
| [AW](../ties/cases/confirmation/AW.py) | 409 | 1795.751 | 1399.522 | 1686.854 | 1037.771 | 1193.292 | 1405.625 | 878.750 | 1001.542 | Door-to-door furniture dispatch by release time and route |
| [AY](../ties/cases/confirmation/AY.py) | 1 | 1780.812 | 1115.312 | 848.500 | 759.250 | 858.708 | 505.438 | 479.709 | 514.062 | Bowling season leader with a playoff tiebreak |
| [AZ](../ties/cases/confirmation/AZ.py) | All | 976.521 | 636.354 | 982.375 | 735.333 | 840.667 | 631.667 | 231.292 | 401.666 | Coastal buoy wave heights by tide cycle |
| [BA](../ties/cases/confirmation/BA.py) | 64 | 3992.479 | 3731.791 | 3638.500 | 2402.896 | 2412.416 | 2184.271 | 2091.229 | 2123.041 | Freight rail consignments by shipper and gross mass |
| [BC](../ties/cases/confirmation/BC.py) | All | 1005.854 | 669.062 | 995.667 | 765.792 | 918.792 | 669.521 | 290.313 | 421.521 | Local camping gear search by pickup time and weight |
| [BD](../ties/cases/confirmation/BD.py) | All | 4035.271 | 3773.188 | 4024.334 | 3789.917 | 3996.396 | 3781.708 | 3592.042 | 3633.271 | Aquarium display cards by tank and rotation slot |
| [BE](../ties/cases/confirmation/BE.py) | 1 | 1966.583 | 1678.333 | 1097.062 | 236.583 | 481.188 | 123.000 | 120.334 | 169.000 | Seaside gift shop search highlight |
| [BG](../ties/cases/confirmation/BG.py) | 64 | 909.854 | 664.396 | 626.979 | 233.312 | 221.958 | 130.708 | 136.812 | 239.688 | Road repair inspections by district and open defects |
| [BH](../ties/cases/confirmation/BH.py) | 2048 | 1184.021 | 833.105 | 2253.229 | 387.938 | 863.125 | 830.187 | 795.146 | 237.667 | Bicycle chainring lots by model and tooth count |
| [BI](../ties/cases/confirmation/BI.py) | All | 1441.646 | 1127.854 | 1438.104 | 748.042 | 1345.229 | 1131.501 | 1157.292 | 564.146 | Archive files by compound suffix and extraction size |
| [BK](../ties/cases/confirmation/BK.py) | All | 1306.896 | 868.167 | 1306.813 | 535.708 | 1145.667 | 853.792 | 947.270 | 353.979 | Offline map tile inventory by zoom sheet and row |
| [BL](../ties/cases/confirmation/BL.py) | All | 1766.625 | 1413.312 | 1756.625 | 1139.750 | 1577.854 | 1404.708 | 1042.396 | 1088.833 | Birdwatching reports by walk and bird name |
| [BN](../ties/cases/confirmation/BN.py) | 409 | 1187.688 | 879.958 | 1035.208 | 276.396 | 723.770 | 879.980 | 642.250 | 148.938 | Weekend market stall reservations by unloading time |
| [BO](../ties/cases/confirmation/BO.py) | All | 1321.771 | 719.812 | 1323.854 | 799.125 | 968.750 | 717.562 | 472.896 | 604.792 | Help articles by weekly readership in one section |
| [BP](../ties/cases/confirmation/BP.py) | 40 | 1032.729 | 483.542 | 459.666 | 573.562 | 737.208 | 363.625 | 227.458 | 291.375 | Orchestra rehearsal rooms for one start time |
| [BR](../ties/cases/confirmation/BR.py) | All | 1137.542 | 536.792 | 1143.521 | 630.521 | 780.604 | 534.333 | 279.959 | 416.500 | Single-hall motor show booth directory |
| [BS](../ties/cases/confirmation/BS.py) | 20 | 804.812 | 407.437 | 413.000 | 504.709 | 651.021 | 304.750 | 226.833 | 279.625 | Board game bronze badges by unlock round |
| [BT](../ties/cases/confirmation/BT.py) | 409 | 1925.333 | 1436.771 | 1822.625 | 1527.938 | 1682.875 | 1423.479 | 1553.209 | 1697.021 | Cabinet rail cuts at one saw setting |
| [BV](../ties/cases/confirmation/BV.py) | 1 | 902.771 | 446.291 | 368.438 | 330.291 | 470.896 | 286.041 | 221.042 | 266.750 | Hiking pack availability after a shared restock |
| [BW](../ties/cases/confirmation/BW.py) | All | 4552.667 | 3770.271 | 4468.542 | 4051.959 | 4171.480 | 3784.562 | 3531.604 | 3632.166 | Paper mill reel scanner logs |
| [BX](../ties/cases/confirmation/BX.py) | 64 | 1625.333 | 1100.042 | 1116.229 | 1198.062 | 1363.354 | 989.312 | 1187.542 | 898.145 | Print shop paper sizes for a single stock run |
| [BZ](../ties/cases/confirmation/BZ.py) | 409 | 1200.542 | 804.730 | 1118.771 | 428.979 | 769.479 | 811.854 | 686.270 | 325.833 | Desk lamp finishes by colour code and arm length |
| [CA](../ties/cases/confirmation/CA.py) | All | 1050.479 | 746.083 | 1047.396 | 637.438 | 1120.146 | 747.458 | 277.834 | 377.396 | Trainset maintenance cards by scheduled start |
| [CB](../ties/cases/confirmation/CB.py) | 1 | 1184.125 | 1150.083 | 951.855 | 241.458 | 210.605 | 109.521 | 110.541 | 159.042 | First marine cargo lot by berth and commodity |
| [CD](../ties/cases/confirmation/CD.py) | 64 | 1043.646 | 809.500 | 498.333 | 332.813 | 526.792 | 200.709 | 123.000 | 203.395 | Cartoon shot review queue |
| [CE](../ties/cases/confirmation/CE.py) | 2048 | 4310.042 | 3924.458 | 5445.958 | 2102.459 | 2506.001 | 3902.062 | 2397.604 | 1985.438 | Warehouse bin adjustments by product and unit change |
| [CG](../ties/cases/confirmation/CG.py) | 40 | 1070.125 | 704.292 | 502.479 | 383.812 | 592.396 | 205.479 | 155.895 | 213.313 | Campaign level unlocks across four routes |
| [CH](../ties/cases/confirmation/CH.py) | All | 868.833 | 751.771 | 871.354 | 712.458 | 853.105 | 754.312 | 443.562 | 536.792 | Library book holds by active waiting time |
| [CI](../ties/cases/confirmation/CI.py) | All | 985.792 | 622.417 | 969.583 | 594.021 | 1037.083 | 622.354 | 257.729 | 351.104 | Short-term weather summaries by station and forecast hour |
| [CK](../ties/cases/confirmation/CK.py) | 2048 | 2441.916 | 1920.604 | 3301.834 | 1446.542 | 1737.583 | 1917.042 | 1490.938 | 1254.354 | Wholesale tea blend sell sheet |
| [CL](../ties/cases/confirmation/CL.py) | All | 1211.896 | 571.730 | 1207.021 | 650.562 | 882.667 | 569.396 | 264.438 | 434.562 | Ski lift queues by estimate source and wait time |
| [CM](../ties/cases/confirmation/CM.py) | 40 | 4413.917 | 3764.166 | 3662.916 | 261.541 | 331.125 | 220.375 | 178.771 | 224.083 | Print spool priority and pickup deadlines |
| [CO](../ties/cases/confirmation/CO.py) | All | 1223.562 | 713.875 | 1227.749 | 632.020 | 947.917 | 712.792 | 621.021 | 419.125 | Public garden path sign print runs |
| [CP](../ties/cases/confirmation/CP.py) | 20 | 1518.521 | 924.563 | 745.208 | 265.437 | 369.396 | 178.583 | 167.208 | 270.791 | Toy train sets by car count and coupled length |
| [CQ](../ties/cases/confirmation/CQ.py) | 409 | 1104.000 | 590.646 | 869.625 | 502.584 | 593.000 | 590.020 | 213.792 | 316.438 | Walking race checkpoint standings |
| [CS](../ties/cases/confirmation/CS.py) | 1 | 1205.376 | 669.729 | 379.875 | 303.708 | 527.812 | 263.021 | 197.042 | 247.146 | Choosing a textile roll by usable width |
| [CT](../ties/cases/confirmation/CT.py) | All | 1250.792 | 623.062 | 1245.854 | 648.125 | 924.417 | 618.562 | 284.896 | 442.208 | Stage scenery loading by wave and cart |

### 64 rows on 3.13.18

| Code | Request | Pairs | Passes | Heap | Buckets | Runs | DC | Radix | Chains | Application |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| [B](../ties/cases/confirmation/B.py) | 20 | 14.084 | 14.124 | 17.459 | 6.979 | 5.833 | 14.146 | 2.312 | 2.438 | Book editions by catalogue code |
| [C](../ties/cases/confirmation/C.py) | 6 | 24.458 | 21.520 | 24.729 | 7.896 | 6.021 | 7.396 | 4.833 | 3.479 | Small theatre performance dates and opening times |
| [D](../ties/cases/confirmation/D.py) | All | 7.646 | 5.708 | 7.729 | 11.459 | 11.188 | 5.750 | 2.708 | 3.333 | Upholstery workshop repairs by ticket and urgency |
| [F](../ties/cases/confirmation/F.py) | All | 14.729 | 12.459 | 14.834 | 12.146 | 11.938 | 12.479 | 3.396 | 4.000 | Weather chart readings by minute and station |
| [G](../ties/cases/confirmation/G.py) | 64 | 9.334 | 6.666 | 9.375 | 13.062 | 12.750 | 6.771 | 6.833 | 6.458 | Album contact sheet by photo session |
| [H](../ties/cases/confirmation/H.py) | 32 | 10.209 | 10.313 | 22.084 | 7.500 | 6.792 | 10.271 | 2.500 | 3.417 | Six-aisle conveyor loading order |
| [J](../ties/cases/confirmation/J.py) | 1 | 58.667 | 55.021 | 55.209 | 8.250 | 6.229 | 4.125 | 2.750 | 2.938 | City guide bike rental docks by map code |
| [K](../ties/cases/confirmation/K.py) | All | 6.229 | 7.062 | 6.250 | 11.479 | 10.834 | 7.042 | 3.333 | 3.417 | Bakery oven tickets and pickup slots |
| [L](../ties/cases/confirmation/L.py) | All | 9.937 | 7.104 | 9.875 | 12.938 | 18.791 | 7.125 | 8.625 | 6.458 | Spare parts by code and bin stock |
| [N](../ties/cases/confirmation/N.py) | 32 | 20.709 | 20.813 | 32.584 | 13.812 | 16.562 | 20.167 | 9.562 | 9.771 | Board game editions by category and title |
| [O](../ties/cases/confirmation/O.py) | All | 9.771 | 6.708 | 9.875 | 12.438 | 18.354 | 6.792 | 8.187 | 6.333 | Gallery artworks by exhibition slot and frame width |
| [Q](../ties/cases/confirmation/Q.py) | All | 6.584 | 5.333 | 6.708 | 10.854 | 15.896 | 5.354 | 3.688 | 4.312 | Courier waypoints by arrival window |
| [R](../ties/cases/confirmation/R.py) | All | 56.751 | 53.230 | 56.459 | 59.626 | 65.854 | 53.416 | 55.208 | 53.125 | Knitting patterns by yarn size and required metres |
| [S](../ties/cases/confirmation/S.py) | 20 | 9.687 | 6.875 | 15.333 | 7.438 | 9.834 | 6.896 | 5.875 | 4.500 | Music practice takes by session and missed beats |
| [U](../ties/cases/confirmation/U.py) | All | 15.667 | 14.188 | 15.917 | 19.479 | 25.562 | 14.333 | 12.208 | 12.875 | Walking path sign panels by post and destination |
| [V](../ties/cases/confirmation/V.py) | 1 | 18.750 | 16.188 | 15.125 | 5.958 | 6.458 | 4.729 | 3.167 | 3.375 | Embroidery kit offers for a craft marketplace feature |
| [W](../ties/cases/confirmation/W.py) | All | 7.583 | 6.041 | 7.584 | 7.291 | 11.167 | 6.062 | 3.667 | 5.209 | Weekly cinema showtimes by screening day and start time |
| [Y](../ties/cases/confirmation/Y.py) | 20 | 7.771 | 5.833 | 14.188 | 5.271 | 8.000 | 5.959 | 2.875 | 3.209 | Factory tool calibration queue by week and fixture |
| [Z](../ties/cases/confirmation/Z.py) | 6 | 62.396 | 59.855 | 62.021 | 10.875 | 13.208 | 13.896 | 10.958 | 10.938 | Conference talks by room and in-person demand |
| [AA](../ties/cases/confirmation/AA.py) | All | 8.167 | 5.959 | 8.250 | 7.062 | 11.979 | 6.000 | 4.146 | 5.104 | Orchard deliveries by crate size and arrival slot |
| [AC](../ties/cases/confirmation/AC.py) | All | 18.709 | 16.646 | 18.770 | 17.625 | 20.625 | 16.625 | 15.479 | 14.959 | Weekday recycling pickups by collection site |
| [AD](../ties/cases/confirmation/AD.py) | 64 | 22.729 | 20.125 | 22.895 | 21.250 | 26.209 | 20.230 | 18.833 | 19.312 | Garden seed packet restocking by display season |
| [AF](../ties/cases/confirmation/AF.py) | All | 52.625 | 51.771 | 53.062 | 52.209 | 57.000 | 51.854 | 49.001 | 49.500 | 3D print queue by filament and estimated duration |
| [AG](../ties/cases/confirmation/AG.py) | 1 | 22.250 | 19.666 | 18.520 | 5.333 | 6.562 | 5.542 | 3.021 | 3.750 | Vintage camera listings by condition and model |
| [AH](../ties/cases/confirmation/AH.py) | 1 | 61.605 | 58.895 | 56.980 | 8.625 | 6.312 | 4.271 | 2.583 | 2.667 | First Markdown diagnostic by file and line |
| [AJ](../ties/cases/confirmation/AJ.py) | 64 | 9.250 | 6.833 | 9.312 | 13.291 | 13.041 | 6.896 | 6.562 | 6.479 | Museum ceramics stocktake by accession and shelf |
| [AK](../ties/cases/confirmation/AK.py) | 32 | 18.166 | 17.125 | 27.666 | 10.104 | 8.834 | 17.105 | 3.167 | 4.354 | Relay heat seeding by qualifying time and club |
| [AL](../ties/cases/confirmation/AL.py) | All | 16.020 | 15.459 | 16.188 | 13.416 | 12.292 | 15.459 | 4.375 | 4.291 | Textbook chapter entries by code and print length |
| [AN](../ties/cases/confirmation/AN.py) | All | 51.334 | 49.854 | 51.313 | 17.416 | 17.646 | 49.938 | 8.521 | 9.209 | Retail returns by ticket and receipt line |
| [AO](../ties/cases/confirmation/AO.py) | All | 12.334 | 10.791 | 12.292 | 12.208 | 12.312 | 10.854 | 3.438 | 4.000 | Solar panel readings by site and panel tag |
| [AP](../ties/cases/confirmation/AP.py) | 20 | 7.917 | 6.834 | 14.021 | 7.813 | 7.021 | 6.875 | 2.271 | 3.208 | Farm stand pickup bins by ticket and product |
| [AR](../ties/cases/confirmation/AR.py) | All | 6.562 | 6.438 | 6.646 | 11.562 | 10.979 | 6.312 | 2.917 | 3.958 | Bus frequency changes by effective minute and route |
| [AS](../ties/cases/confirmation/AS.py) | 1 | 20.584 | 18.209 | 17.604 | 12.792 | 14.834 | 12.541 | 10.000 | 10.771 | Art fair stall directory by zone and display name |
| [AT](../ties/cases/confirmation/AT.py) | All | 25.458 | 22.792 | 25.667 | 20.312 | 22.791 | 22.834 | 15.354 | 16.000 | Volunteer shift timetable by reporting point |
| [AV](../ties/cases/confirmation/AV.py) | 20 | 51.709 | 48.792 | 58.208 | 33.438 | 34.791 | 48.916 | 29.562 | 30.520 | Observatory images by night and star width |
| [AW](../ties/cases/confirmation/AW.py) | 6 | 16.938 | 14.604 | 18.583 | 11.541 | 13.834 | 13.834 | 9.084 | 11.021 | Door-to-door furniture dispatch by release time and route |
| [AY](../ties/cases/confirmation/AY.py) | 1 | 17.041 | 13.375 | 14.041 | 11.000 | 13.125 | 10.479 | 8.125 | 8.688 | Bowling season leader with a playoff tiebreak |
| [AZ](../ties/cases/confirmation/AZ.py) | All | 8.209 | 5.917 | 8.250 | 8.584 | 11.083 | 5.938 | 3.666 | 4.354 | Coastal buoy wave heights by tide cycle |
| [BA](../ties/cases/confirmation/BA.py) | 64 | 54.875 | 52.749 | 54.959 | 42.209 | 44.042 | 52.729 | 36.666 | 37.125 | Freight rail consignments by shipper and gross mass |
| [BC](../ties/cases/confirmation/BC.py) | All | 8.062 | 6.125 | 8.125 | 8.771 | 11.562 | 6.167 | 4.167 | 4.333 | Local camping gear search by pickup time and weight |
| [BD](../ties/cases/confirmation/BD.py) | All | 57.355 | 53.645 | 57.459 | 55.416 | 59.042 | 53.625 | 53.125 | 53.584 | Aquarium display cards by tank and rotation slot |
| [BE](../ties/cases/confirmation/BE.py) | 1 | 20.312 | 16.020 | 16.416 | 15.792 | 19.000 | 16.771 | 15.000 | 15.271 | Seaside gift shop search highlight |
| [BG](../ties/cases/confirmation/BG.py) | 64 | 10.688 | 8.792 | 10.729 | 9.646 | 13.375 | 8.917 | 6.875 | 7.438 | Road repair inspections by district and open defects |
| [BH](../ties/cases/confirmation/BH.py) | 32 | 8.459 | 5.021 | 17.354 | 6.333 | 9.562 | 5.083 | 4.562 | 4.375 | Bicycle chainring lots by model and tooth count |
| [BI](../ties/cases/confirmation/BI.py) | All | 11.896 | 9.709 | 11.979 | 9.875 | 14.251 | 9.750 | 9.541 | 8.084 | Archive files by compound suffix and extraction size |
| [BK](../ties/cases/confirmation/BK.py) | All | 8.458 | 5.250 | 8.542 | 6.667 | 11.208 | 5.292 | 6.084 | 4.708 | Offline map tile inventory by zoom sheet and row |
| [BL](../ties/cases/confirmation/BL.py) | All | 22.729 | 16.104 | 21.979 | 18.896 | 23.166 | 15.104 | 18.250 | 19.541 | Birdwatching reports by walk and bird name |
| [BN](../ties/cases/confirmation/BN.py) | 6 | 8.959 | 6.583 | 9.396 | 5.438 | 9.000 | 8.167 | 5.083 | 4.604 | Weekend market stall reservations by unloading time |
| [BO](../ties/cases/confirmation/BO.py) | All | 12.709 | 8.375 | 12.729 | 9.771 | 12.875 | 8.375 | 7.771 | 7.792 | Help articles by weekly readership in one section |
| [BP](../ties/cases/confirmation/BP.py) | 1 | 9.084 | 4.709 | 5.708 | 5.250 | 8.792 | 6.271 | 3.458 | 4.042 | Orchestra rehearsal rooms for one start time |
| [BR](../ties/cases/confirmation/BR.py) | All | 8.979 | 5.229 | 9.208 | 6.812 | 10.042 | 5.291 | 4.750 | 4.750 | Single-hall motor show booth directory |
| [BS](../ties/cases/confirmation/BS.py) | 20 | 8.708 | 4.771 | 14.834 | 6.312 | 9.875 | 4.875 | 4.167 | 4.417 | Board game bronze badges by unlock round |
| [BT](../ties/cases/confirmation/BT.py) | 6 | 20.958 | 17.000 | 21.229 | 18.333 | 22.104 | 20.958 | 17.584 | 16.417 | Cabinet rail cuts at one saw setting |
| [BV](../ties/cases/confirmation/BV.py) | 1 | 9.084 | 4.896 | 5.708 | 5.292 | 8.937 | 6.375 | 3.459 | 4.125 | Hiking pack availability after a shared restock |
| [BW](../ties/cases/confirmation/BW.py) | All | 53.084 | 49.062 | 52.708 | 50.271 | 53.959 | 49.062 | 48.583 | 48.500 | Paper mill reel scanner logs |
| [BX](../ties/cases/confirmation/BX.py) | 64 | 16.667 | 11.604 | 16.750 | 13.438 | 16.792 | 11.625 | 13.959 | 13.312 | Print shop paper sizes for a single stock run |
| [BZ](../ties/cases/confirmation/BZ.py) | 6 | 9.229 | 7.208 | 9.916 | 4.854 | 6.833 | 8.209 | 4.750 | 4.062 | Desk lamp finishes by colour code and arm length |
| [CA](../ties/cases/confirmation/CA.py) | All | 7.542 | 6.084 | 7.583 | 8.312 | 13.834 | 6.125 | 4.250 | 4.875 | Trainset maintenance cards by scheduled start |
| [CB](../ties/cases/confirmation/CB.py) | 1 | 15.042 | 14.875 | 13.500 | 4.438 | 4.354 | 4.000 | 2.375 | 3.041 | First marine cargo lot by berth and commodity |
| [CD](../ties/cases/confirmation/CD.py) | 64 | 8.562 | 6.834 | 8.625 | 9.041 | 14.563 | 6.875 | 5.125 | 5.271 | Cartoon shot review queue |
| [CE](../ties/cases/confirmation/CE.py) | 32 | 55.022 | 51.708 | 64.708 | 29.480 | 33.188 | 51.855 | 29.208 | 27.021 | Warehouse bin adjustments by product and unit change |
| [CG](../ties/cases/confirmation/CG.py) | 1 | 8.271 | 6.333 | 6.229 | 4.479 | 5.417 | 4.146 | 1.980 | 2.750 | Campaign level unlocks across four routes |
| [CH](../ties/cases/confirmation/CH.py) | All | 11.291 | 8.791 | 11.479 | 11.375 | 15.500 | 8.750 | 7.042 | 8.167 | Library book holds by active waiting time |
| [CI](../ties/cases/confirmation/CI.py) | All | 8.062 | 6.042 | 8.124 | 9.021 | 15.229 | 6.104 | 4.542 | 5.042 | Short-term weather summaries by station and forecast hour |
| [CK](../ties/cases/confirmation/CK.py) | 32 | 29.062 | 25.812 | 38.145 | 22.021 | 25.812 | 25.895 | 21.437 | 20.020 | Wholesale tea blend sell sheet |
| [CL](../ties/cases/confirmation/CL.py) | All | 9.166 | 5.125 | 9.167 | 7.125 | 11.521 | 5.167 | 4.479 | 4.562 | Ski lift queues by estimate source and wait time |
| [CM](../ties/cases/confirmation/CM.py) | 1 | 61.104 | 57.291 | 57.709 | 3.916 | 4.375 | 4.375 | 1.855 | 2.458 | Print spool priority and pickup deadlines |
| [CO](../ties/cases/confirmation/CO.py) | All | 9.250 | 6.812 | 9.334 | 7.125 | 12.375 | 6.833 | 6.771 | 5.042 | Public garden path sign print runs |
| [CP](../ties/cases/confirmation/CP.py) | 20 | 13.750 | 9.729 | 20.438 | 10.417 | 14.854 | 9.792 | 7.792 | 8.376 | Toy train sets by car count and coupled length |
| [CQ](../ties/cases/confirmation/CQ.py) | 6 | 9.062 | 5.334 | 8.979 | 5.562 | 7.646 | 7.750 | 3.208 | 4.083 | Walking race checkpoint standings |
| [CS](../ties/cases/confirmation/CS.py) | 1 | 9.417 | 6.208 | 6.458 | 5.375 | 8.875 | 5.958 | 3.042 | 4.021 | Choosing a textile roll by usable width |
| [CT](../ties/cases/confirmation/CT.py) | All | 8.791 | 5.396 | 8.875 | 7.125 | 11.792 | 5.417 | 4.333 | 4.917 | Stage scenery loading by wave and cart |

### 64 rows on 3.15.3

| Code | Request | Pairs | Passes | Heap | Buckets | Runs | DC | Radix | Chains | Application |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| [B](../ties/cases/confirmation/B.py) | 20 | 15.959 | 15.125 | 19.625 | 7.312 | 4.979 | 15.042 | 2.459 | 2.542 | Book editions by catalogue code |
| [C](../ties/cases/confirmation/C.py) | 6 | 24.916 | 21.084 | 25.209 | 8.166 | 5.979 | 6.958 | 5.375 | 3.624 | Small theatre performance dates and opening times |
| [D](../ties/cases/confirmation/D.py) | All | 8.771 | 5.958 | 8.854 | 11.021 | 8.688 | 6.000 | 2.812 | 3.458 | Upholstery workshop repairs by ticket and urgency |
| [F](../ties/cases/confirmation/F.py) | All | 16.688 | 13.521 | 16.667 | 12.125 | 9.854 | 13.583 | 3.688 | 4.292 | Weather chart readings by minute and station |
| [G](../ties/cases/confirmation/G.py) | 64 | 10.125 | 6.854 | 10.188 | 12.729 | 10.250 | 6.959 | 7.750 | 7.208 | Album contact sheet by photo session |
| [H](../ties/cases/confirmation/H.py) | 32 | 11.041 | 10.021 | 25.584 | 7.625 | 5.666 | 10.000 | 2.625 | 3.542 | Six-aisle conveyor loading order |
| [J](../ties/cases/confirmation/J.py) | 1 | 58.751 | 54.459 | 54.291 | 7.646 | 5.917 | 3.625 | 2.791 | 2.854 | City guide bike rental docks by map code |
| [K](../ties/cases/confirmation/K.py) | All | 6.833 | 7.167 | 6.812 | 11.146 | 8.291 | 7.125 | 3.583 | 3.396 | Bakery oven tickets and pickup slots |
| [L](../ties/cases/confirmation/L.py) | All | 10.417 | 7.250 | 10.459 | 12.188 | 15.687 | 7.250 | 9.396 | 6.854 | Spare parts by code and bin stock |
| [N](../ties/cases/confirmation/N.py) | 32 | 21.855 | 20.000 | 35.062 | 13.834 | 14.791 | 19.917 | 9.771 | 10.062 | Board game editions by category and title |
| [O](../ties/cases/confirmation/O.py) | All | 10.542 | 7.000 | 10.646 | 12.062 | 15.646 | 7.021 | 9.209 | 6.604 | Gallery artworks by exhibition slot and frame width |
| [Q](../ties/cases/confirmation/Q.py) | All | 7.667 | 5.750 | 7.792 | 10.875 | 13.333 | 5.792 | 4.041 | 4.583 | Courier waypoints by arrival window |
| [R](../ties/cases/confirmation/R.py) | All | 58.209 | 54.521 | 57.895 | 60.501 | 64.229 | 54.562 | 57.209 | 54.667 | Knitting patterns by yarn size and required metres |
| [S](../ties/cases/confirmation/S.py) | 20 | 10.500 | 7.042 | 16.834 | 7.604 | 8.938 | 7.083 | 6.500 | 5.104 | Music practice takes by session and missed beats |
| [U](../ties/cases/confirmation/U.py) | All | 18.146 | 15.626 | 18.230 | 20.854 | 23.584 | 15.584 | 13.750 | 14.375 | Walking path sign panels by post and destination |
| [V](../ties/cases/confirmation/V.py) | 1 | 18.792 | 15.292 | 14.979 | 6.000 | 6.125 | 4.438 | 3.250 | 3.334 | Embroidery kit offers for a craft marketplace feature |
| [W](../ties/cases/confirmation/W.py) | All | 9.167 | 6.479 | 9.146 | 7.750 | 9.938 | 6.458 | 4.208 | 5.896 | Weekly cinema showtimes by screening day and start time |
| [Y](../ties/cases/confirmation/Y.py) | 20 | 9.250 | 6.125 | 16.146 | 5.583 | 7.250 | 6.167 | 3.125 | 3.562 | Factory tool calibration queue by week and fixture |
| [Z](../ties/cases/confirmation/Z.py) | 6 | 66.230 | 63.355 | 64.771 | 11.833 | 13.396 | 14.125 | 11.876 | 11.584 | Conference talks by room and in-person demand |
| [AA](../ties/cases/confirmation/AA.py) | All | 9.438 | 6.417 | 9.541 | 7.562 | 10.812 | 6.375 | 4.500 | 5.500 | Orchard deliveries by crate size and arrival slot |
| [AC](../ties/cases/confirmation/AC.py) | All | 20.188 | 17.541 | 20.208 | 18.000 | 20.041 | 17.521 | 16.625 | 16.375 | Weekday recycling pickups by collection site |
| [AD](../ties/cases/confirmation/AD.py) | 64 | 23.980 | 20.021 | 24.042 | 21.104 | 24.271 | 20.084 | 18.458 | 19.021 | Garden seed packet restocking by display season |
| [AF](../ties/cases/confirmation/AF.py) | All | 55.896 | 54.562 | 56.125 | 55.480 | 58.291 | 54.625 | 51.584 | 52.292 | 3D print queue by filament and estimated duration |
| [AG](../ties/cases/confirmation/AG.py) | 1 | 22.146 | 19.521 | 18.375 | 5.250 | 6.042 | 4.625 | 3.083 | 3.917 | Vintage camera listings by condition and model |
| [AH](../ties/cases/confirmation/AH.py) | 1 | 63.604 | 61.541 | 59.000 | 8.875 | 6.312 | 4.062 | 2.792 | 2.854 | First Markdown diagnostic by file and line |
| [AJ](../ties/cases/confirmation/AJ.py) | 64 | 10.125 | 7.000 | 10.229 | 12.667 | 10.396 | 7.104 | 7.479 | 7.229 | Museum ceramics stocktake by accession and shelf |
| [AK](../ties/cases/confirmation/AK.py) | 32 | 20.812 | 18.875 | 32.520 | 10.333 | 7.750 | 18.687 | 3.375 | 4.667 | Relay heat seeding by qualifying time and club |
| [AL](../ties/cases/confirmation/AL.py) | All | 16.583 | 16.146 | 16.812 | 13.375 | 10.416 | 15.375 | 4.791 | 4.542 | Textbook chapter entries by code and print length |
| [AN](../ties/cases/confirmation/AN.py) | All | 55.271 | 52.083 | 55.396 | 17.645 | 15.333 | 52.001 | 8.896 | 9.500 | Retail returns by ticket and receipt line |
| [AO](../ties/cases/confirmation/AO.py) | All | 13.729 | 11.291 | 13.604 | 12.021 | 9.938 | 11.229 | 3.729 | 4.292 | Solar panel readings by site and panel tag |
| [AP](../ties/cases/confirmation/AP.py) | 20 | 8.771 | 6.875 | 16.480 | 7.875 | 6.021 | 6.938 | 2.375 | 3.292 | Farm stand pickup bins by ticket and product |
| [AR](../ties/cases/confirmation/AR.py) | All | 7.125 | 6.375 | 7.167 | 10.625 | 7.938 | 6.375 | 2.917 | 3.833 | Bus frequency changes by effective minute and route |
| [AS](../ties/cases/confirmation/AS.py) | 1 | 22.688 | 19.021 | 19.084 | 13.625 | 14.396 | 12.312 | 10.646 | 11.375 | Art fair stall directory by zone and display name |
| [AT](../ties/cases/confirmation/AT.py) | All | 25.479 | 21.750 | 25.520 | 19.605 | 20.292 | 21.750 | 14.750 | 15.292 | Volunteer shift timetable by reporting point |
| [AV](../ties/cases/confirmation/AV.py) | 20 | 57.563 | 54.709 | 63.313 | 35.834 | 37.000 | 52.604 | 31.667 | 32.875 | Observatory images by night and star width |
| [AW](../ties/cases/confirmation/AW.py) | 6 | 19.417 | 15.521 | 21.105 | 12.584 | 13.562 | 14.041 | 9.979 | 12.312 | Door-to-door furniture dispatch by release time and route |
| [AY](../ties/cases/confirmation/AY.py) | 1 | 17.645 | 11.479 | 13.417 | 10.583 | 10.958 | 8.875 | 6.958 | 8.209 | Bowling season leader with a playoff tiebreak |
| [AZ](../ties/cases/confirmation/AZ.py) | All | 9.333 | 6.167 | 9.334 | 8.792 | 9.375 | 6.146 | 3.875 | 4.479 | Coastal buoy wave heights by tide cycle |
| [BA](../ties/cases/confirmation/BA.py) | 64 | 58.375 | 54.666 | 58.209 | 42.938 | 43.541 | 54.584 | 38.062 | 38.542 | Freight rail consignments by shipper and gross mass |
| [BC](../ties/cases/confirmation/BC.py) | All | 9.792 | 6.604 | 9.916 | 9.166 | 9.896 | 6.562 | 4.459 | 4.667 | Local camping gear search by pickup time and weight |
| [BD](../ties/cases/confirmation/BD.py) | All | 61.020 | 56.020 | 60.938 | 58.416 | 60.208 | 55.895 | 55.666 | 56.041 | Aquarium display cards by tank and rotation slot |
| [BE](../ties/cases/confirmation/BE.py) | 1 | 21.855 | 16.459 | 17.625 | 16.605 | 18.375 | 16.396 | 15.438 | 15.271 | Seaside gift shop search highlight |
| [BG](../ties/cases/confirmation/BG.py) | 64 | 11.604 | 8.729 | 11.708 | 9.646 | 11.625 | 8.812 | 6.812 | 7.271 | Road repair inspections by district and open defects |
| [BH](../ties/cases/confirmation/BH.py) | 32 | 9.791 | 5.271 | 19.480 | 6.812 | 8.875 | 5.292 | 4.875 | 4.625 | Bicycle chainring lots by model and tooth count |
| [BI](../ties/cases/confirmation/BI.py) | All | 12.584 | 9.583 | 12.688 | 9.958 | 13.084 | 9.625 | 9.709 | 7.854 | Archive files by compound suffix and extraction size |
| [BK](../ties/cases/confirmation/BK.py) | All | 9.375 | 5.375 | 9.583 | 7.208 | 10.708 | 5.333 | 6.708 | 4.917 | Offline map tile inventory by zoom sheet and row |
| [BL](../ties/cases/confirmation/BL.py) | All | 20.188 | 14.438 | 20.125 | 16.355 | 18.104 | 14.479 | 17.104 | 16.729 | Birdwatching reports by walk and bird name |
| [BN](../ties/cases/confirmation/BN.py) | 6 | 9.729 | 6.896 | 10.396 | 5.812 | 8.583 | 8.063 | 5.500 | 4.834 | Weekend market stall reservations by unloading time |
| [BO](../ties/cases/confirmation/BO.py) | All | 13.584 | 7.958 | 13.666 | 9.666 | 11.646 | 8.000 | 7.375 | 7.396 | Help articles by weekly readership in one section |
| [BP](../ties/cases/confirmation/BP.py) | 1 | 10.416 | 4.979 | 6.208 | 5.666 | 7.584 | 5.542 | 3.750 | 4.416 | Orchestra rehearsal rooms for one start time |
| [BR](../ties/cases/confirmation/BR.py) | All | 9.771 | 5.208 | 9.875 | 6.833 | 8.750 | 5.167 | 4.688 | 4.708 | Single-hall motor show booth directory |
| [BS](../ties/cases/confirmation/BS.py) | 20 | 9.729 | 5.021 | 16.875 | 6.875 | 8.625 | 5.125 | 4.458 | 4.667 | Board game bronze badges by unlock round |
| [BT](../ties/cases/confirmation/BT.py) | 6 | 23.166 | 18.229 | 23.833 | 19.979 | 22.062 | 22.000 | 19.167 | 18.041 | Cabinet rail cuts at one saw setting |
| [BV](../ties/cases/confirmation/BV.py) | 1 | 10.188 | 5.042 | 6.209 | 5.792 | 7.542 | 5.604 | 3.708 | 4.500 | Hiking pack availability after a shared restock |
| [BW](../ties/cases/confirmation/BW.py) | All | 59.375 | 52.562 | 59.562 | 56.583 | 59.396 | 53.229 | 53.292 | 53.209 | Paper mill reel scanner logs |
| [BX](../ties/cases/confirmation/BX.py) | 64 | 20.459 | 13.437 | 20.417 | 15.729 | 17.541 | 13.542 | 16.625 | 16.188 | Print shop paper sizes for a single stock run |
| [BZ](../ties/cases/confirmation/BZ.py) | 6 | 10.896 | 7.791 | 11.874 | 5.583 | 7.104 | 8.313 | 5.562 | 4.667 | Desk lamp finishes by colour code and arm length |
| [CA](../ties/cases/confirmation/CA.py) | All | 9.084 | 6.750 | 9.166 | 9.000 | 12.521 | 6.750 | 4.875 | 5.333 | Trainset maintenance cards by scheduled start |
| [CB](../ties/cases/confirmation/CB.py) | 1 | 17.396 | 16.271 | 15.354 | 4.979 | 4.458 | 3.542 | 2.667 | 3.458 | First marine cargo lot by berth and commodity |
| [CD](../ties/cases/confirmation/CD.py) | 64 | 9.709 | 7.042 | 9.833 | 9.229 | 12.646 | 7.083 | 5.479 | 5.708 | Cartoon shot review queue |
| [CE](../ties/cases/confirmation/CE.py) | 32 | 58.875 | 54.250 | 70.125 | 31.355 | 33.750 | 54.562 | 31.354 | 28.730 | Warehouse bin adjustments by product and unit change |
| [CG](../ties/cases/confirmation/CG.py) | 1 | 9.250 | 6.354 | 6.333 | 4.625 | 5.167 | 3.312 | 2.042 | 2.896 | Campaign level unlocks across four routes |
| [CH](../ties/cases/confirmation/CH.py) | All | 12.209 | 8.416 | 12.250 | 11.083 | 12.709 | 8.417 | 6.688 | 8.042 | Library book holds by active waiting time |
| [CI](../ties/cases/confirmation/CI.py) | All | 8.666 | 5.958 | 8.729 | 8.666 | 11.834 | 5.979 | 4.542 | 5.042 | Short-term weather summaries by station and forecast hour |
| [CK](../ties/cases/confirmation/CK.py) | 32 | 29.145 | 24.584 | 39.105 | 21.312 | 23.895 | 24.417 | 20.709 | 18.916 | Wholesale tea blend sell sheet |
| [CL](../ties/cases/confirmation/CL.py) | All | 10.541 | 5.375 | 10.542 | 7.583 | 10.083 | 5.416 | 4.750 | 4.812 | Ski lift queues by estimate source and wait time |
| [CM](../ties/cases/confirmation/CM.py) | 1 | 60.667 | 55.125 | 56.938 | 3.916 | 4.167 | 3.208 | 1.895 | 2.500 | Print spool priority and pickup deadlines |
| [CO](../ties/cases/confirmation/CO.py) | All | 10.354 | 6.708 | 10.458 | 7.375 | 11.126 | 6.729 | 7.209 | 5.292 | Public garden path sign print runs |
| [CP](../ties/cases/confirmation/CP.py) | 20 | 14.875 | 9.271 | 21.666 | 10.250 | 12.791 | 9.271 | 7.542 | 8.062 | Toy train sets by car count and coupled length |
| [CQ](../ties/cases/confirmation/CQ.py) | 6 | 9.854 | 5.458 | 9.771 | 5.812 | 6.729 | 7.125 | 3.375 | 4.208 | Walking race checkpoint standings |
| [CS](../ties/cases/confirmation/CS.py) | 1 | 11.438 | 7.083 | 6.833 | 6.021 | 8.417 | 5.542 | 3.417 | 4.334 | Choosing a textile roll by usable width |
| [CT](../ties/cases/confirmation/CT.py) | All | 10.104 | 5.667 | 10.166 | 7.625 | 10.625 | 5.708 | 4.667 | 5.292 | Stage scenery loading by wave and cart |
