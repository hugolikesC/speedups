# Portable ranking on 72 reserved jobs

**DC missed the 1.10× primary target.** The fastest fixed control divided by DC gave 0.9166× and 0.9313× at 4,096 rows. Each build had to clear the target. The two builds used one Apple Silicon Mac.

[Plan](PLAN.md) · [Development choice](choice.json) · [Schedules](confirmation.json) · [Python 3.13 observations](confirmation313.json) · [Python 3.15 observations](confirmation315.json)

The input and modules were already in memory. Each time covers a single function call including its setup, callbacks and output tuple. No stored answers were used. Startup, imports, generating inputs, checking the returned objects and dropping the result were outside the clock. Python and hardware state could warm. Every output matched by identity and position. These are designed synthetic applications.

Take the median of 12 rounds for each application. The totals below add all 72 medians, equally weighting one job from each application. Smaller times are better. A ratio above 1 favors DC. Wins, ties and losses compare the selected method against each row using unrounded per-job medians. Hindsight picks a different control where useful, after seeing the times. It has no selection cost.

The fixed controls are Pairs, Passes, Heap, Buckets, Runs. The separate goal against Pairs was 1.20× on both builds at 4,096 rows.

## Development

The four columns show summed in-memory medians for 27 jobs, in milliseconds. The selection rule takes the product across columns. Dividing each by the corresponding Pairs total leaves the same ordering.

| Method | 3.13 large | 3.13 small | 3.15 large | 3.15 small |
| --- | ---: | ---: | ---: | ---: |
| Pairs | 51.6190 | 0.5877 | 51.0005 | 0.6217 |
| Passes | 40.9985 | 0.5144 | 41.3265 | 0.5277 |
| Heap | 47.4505 | 0.6233 | 48.5987 | 0.6563 |
| Buckets | 26.0237 | 0.4458 | 26.9781 | 0.4653 |
| Runs | 31.5701 | 0.5035 | 30.6134 | 0.4863 |
| DA | 31.3253 | 0.5148 | 30.1242 | 0.4975 |
| DB | 28.7365 | 0.5080 | 28.4765 | 0.5073 |
| DC | 25.2892 | 0.4454 | 25.3009 | 0.4527 |
| DD | 29.0376 | 0.5154 | 29.3535 | 0.5271 |
| DE | 30.4047 | 0.4738 | 29.5466 | 0.4660 |
| DF | 34.5238 | 0.4900 | 34.8279 | 0.4995 |
| DG | 37.8016 | 0.6234 | 36.0011 | 0.5936 |
| DH | 32.0392 | 0.5190 | 30.7597 | 0.4983 |
| DI | 26.2706 | 0.4651 | 26.7510 | 0.4799 |
| DJ | 44.1933 | 0.5585 | 44.7874 | 0.5646 |
| DK | 26.6442 | 0.4703 | 26.8714 | 0.4834 |
| DL | 78.7047 | 0.9725 | 88.0657 | 1.0445 |
| DM | 27.6933 | 0.4833 | 27.3341 | 0.4882 |
| DN | 28.5615 | 0.4480 | 29.6439 | 0.4617 |
| DO | 30.3774 | 0.4970 | 30.2470 | 0.5045 |

## Work done on the reserved inputs

Secondary callback counts for one pass over all jobs. Each job contributes once. The last column includes every member of each primary tie touching the answer. The untimed work checks used instrumented callbacks.

| Input size | Pairs | DC | Buckets and Runs | Rows in relevant ties |
| ---: | ---: | ---: | ---: | ---: |
| 4,096 | 294,912 | 215,792 | 153,090 | 153,090 |
| 64 | 4,608 | 3,857 | 2,819 | 2,819 |

## Confirmation

### 4,096 rows on CPython 3.13.18

Fastest fixed control **Buckets**. Recorded process nice value 12.

| Method | Total ms | Method / DC | Wins / ties / losses | Worst relative loss for DC |
| --- | ---: | ---: | ---: | --- |
| Pairs | 129.67271 | 1.76633× | 68 / 0 / 4 | AR, 1.5713× the time |
| Passes | 102.86548 | 1.40117× | 52 / 0 / 20 | AN, 1.0285× the time |
| Heap | 114.18556 | 1.55537× | 70 / 0 / 2 | AR, 1.5828× the time |
| Buckets | 67.29148 | 0.91661× | 43 / 0 / 29 | Z, 6.2771× the time |
| Runs | 82.46433 | 1.12328× | 57 / 0 / 15 | Z, 4.1869× the time |
| DC | 73.41375 | 1 | — | — |
| Hindsight | 62.04356 | 0.84512× | — | — |

Largest absolute delay against Buckets was 3.419251 ms for [Z](cases/confirmation/Z.py).

### 4,096 rows on CPython 3.15.3

Fastest fixed control **Buckets**. Recorded process nice value 12.

| Method | Total ms | Method / DC | Wins / ties / losses | Worst relative loss for DC |
| --- | ---: | ---: | ---: | --- |
| Pairs | 129.68225 | 1.71405× | 67 / 0 / 5 | AR, 1.7719× the time |
| Passes | 106.30791 | 1.40510× | 58 / 0 / 14 | BI, 1.0235× the time |
| Heap | 119.18469 | 1.57530× | 69 / 0 / 3 | AR, 1.7759× the time |
| Buckets | 70.45885 | 0.93127× | 48 / 0 / 24 | Z, 6.1281× the time |
| Runs | 79.94517 | 1.05666× | 56 / 0 / 16 | Z, 4.3866× the time |
| DC | 75.65860 | 1 | — | — |
| Hindsight | 64.46022 | 0.85199× | — | — |

Largest absolute delay against Buckets was 3.631041 ms for [Z](cases/confirmation/Z.py).

### 64 rows on CPython 3.13.18

Fastest fixed control **Buckets**. Recorded process nice value 12.

| Method | Total ms | Method / DC | Wins / ties / losses | Worst relative loss for DC |
| --- | ---: | ---: | ---: | --- |
| Pairs | 1.43638 | 1.42663× | 70 / 0 / 2 | K, 1.1615× the time |
| Passes | 1.25158 | 1.24309× | 28 / 2 / 42 | CQ, 1.4613× the time |
| Heap | 1.49455 | 1.48440× | 68 / 0 / 4 | K, 1.1538× the time |
| Buckets | 0.97384 | 0.96723× | 47 / 0 / 25 | AN, 2.8359× the time |
| Runs | 1.15873 | 1.15086× | 56 / 0 / 16 | AN, 2.8194× the time |
| DC | 1.00683 | 1 | — | — |
| Hindsight | 0.86458 | 0.85872× | — | — |

Largest absolute delay against Buckets was 0.032626 ms for [AN](cases/confirmation/AN.py).

### 64 rows on CPython 3.15.3

Fastest fixed control **Buckets**. Recorded process nice value 12.

| Method | Total ms | Method / DC | Wins / ties / losses | Worst relative loss for DC |
| --- | ---: | ---: | ---: | --- |
| Pairs | 1.54825 | 1.49800× | 71 / 0 / 1 | K, 1.0687× the time |
| Passes | 1.30061 | 1.25839× | 34 / 0 / 38 | CQ, 1.2622× the time |
| Heap | 1.62131 | 1.56869× | 71 / 0 / 1 | K, 1.0653× the time |
| Buckets | 1.01525 | 0.98230× | 53 / 0 / 19 | AN, 3.0381× the time |
| Runs | 1.09059 | 1.05519× | 52 / 0 / 20 | AN, 3.4168× the time |
| DC | 1.03354 | 1 | — | — |
| Hindsight | 0.88998 | 0.86109× | — | — |

Largest absolute delay against Buckets was 0.035625 ms for [AN](cases/confirmation/AN.py).

## Each application

The fixed order below matches the archived jobs. Timings are medians in microseconds. All denotes a full request. Select a code to inspect the generator and key functions.

### 4,096 rows on 3.13.18

| Code | Request | Pairs | Passes | Heap | Buckets | Runs | DC | Application |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| [B](cases/confirmation/B.py) | 20 | 1002.354 | 1112.104 | 863.250 | 416.688 | 218.042 | 126.062 | Book editions by catalogue code |
| [C](cases/confirmation/C.py) | 409 | 2254.875 | 1839.833 | 1933.854 | 917.854 | 753.645 | 1832.854 | Small theatre performance dates and opening times |
| [D](cases/confirmation/D.py) | All | 990.230 | 681.083 | 989.855 | 1056.646 | 1007.479 | 665.333 | Upholstery workshop repairs by ticket and urgency |
| [F](cases/confirmation/F.py) | All | 1502.249 | 1069.729 | 1495.333 | 1088.687 | 1043.417 | 1076.458 | Weather chart readings by minute and station |
| [G](cases/confirmation/G.py) | 64 | 1227.771 | 974.292 | 465.938 | 849.521 | 678.333 | 238.125 | Album contact sheet by photo session |
| [H](cases/confirmation/H.py) | 2048 | 733.562 | 850.333 | 1942.604 | 555.625 | 429.896 | 847.604 | Six-aisle conveyor loading order |
| [J](cases/confirmation/J.py) | 40 | 4236.458 | 3876.041 | 3430.208 | 849.500 | 687.041 | 210.875 | City guide bike rental docks by map code |
| [K](cases/confirmation/K.py) | All | 541.188 | 540.208 | 540.062 | 885.625 | 716.688 | 536.646 | Bakery oven tickets and pickup slots |
| [L](cases/confirmation/L.py) | All | 1201.354 | 819.105 | 1195.021 | 962.688 | 1516.854 | 811.833 | Spare parts by code and bin stock |
| [N](cases/confirmation/N.py) | 2048 | 1450.792 | 1845.771 | 2526.751 | 849.542 | 1013.250 | 1877.646 | Board game editions by category and title |
| [O](cases/confirmation/O.py) | All | 1212.646 | 816.104 | 1205.667 | 962.063 | 1520.312 | 818.167 | Gallery artworks by exhibition slot and frame width |
| [Q](cases/confirmation/Q.py) | All | 517.937 | 372.625 | 522.604 | 690.021 | 1023.875 | 376.896 | Courier waypoints by arrival window |
| [R](cases/confirmation/R.py) | All | 4162.375 | 3730.771 | 4161.271 | 3910.771 | 4612.751 | 3693.874 | Knitting patterns by yarn size and required metres |
| [S](cases/confirmation/S.py) | 20 | 1234.167 | 878.750 | 400.875 | 500.834 | 705.000 | 172.562 | Music practice takes by session and missed beats |
| [U](cases/confirmation/U.py) | All | 1621.938 | 1418.042 | 1600.583 | 1408.000 | 1959.667 | 1414.000 | Walking path sign panels by post and destination |
| [V](cases/confirmation/V.py) | 1 | 1778.646 | 1460.938 | 909.563 | 481.063 | 663.792 | 130.188 | Embroidery kit offers for a craft marketplace feature |
| [W](cases/confirmation/W.py) | All | 892.145 | 451.979 | 902.480 | 501.437 | 728.375 | 449.416 | Weekly cinema showtimes by screening day and start time |
| [Y](cases/confirmation/Y.py) | 20 | 990.542 | 565.770 | 368.209 | 220.021 | 441.312 | 167.125 | Factory tool calibration queue by week and fixture |
| [Z](cases/confirmation/Z.py) | 409 | 4610.083 | 4079.521 | 4387.605 | 647.937 | 971.417 | 4067.188 | Conference talks by room and in-person demand |
| [AA](cases/confirmation/AA.py) | All | 1171.917 | 651.291 | 1174.188 | 537.646 | 952.062 | 655.938 | Orchard deliveries by crate size and arrival slot |
| [AC](cases/confirmation/AC.py) | All | 1837.979 | 1327.959 | 1824.833 | 1348.479 | 1570.812 | 1332.708 | Weekday recycling pickups by collection site |
| [AD](cases/confirmation/AD.py) | 64 | 2061.292 | 1535.000 | 1388.479 | 497.854 | 721.542 | 473.771 | Garden seed packet restocking by display season |
| [AF](cases/confirmation/AF.py) | All | 3781.584 | 3318.229 | 3782.188 | 3338.334 | 3572.938 | 3344.979 | 3D print queue by filament and estimated duration |
| [AG](cases/confirmation/AG.py) | 40 | 2159.625 | 1600.229 | 1255.896 | 314.853 | 533.396 | 286.729 | Vintage camera listings by condition and model |
| [AH](cases/confirmation/AH.py) | 1 | 4827.667 | 4419.770 | 3845.396 | 996.958 | 834.771 | 139.417 | First Markdown diagnostic by file and line |
| [AJ](cases/confirmation/AJ.py) | 64 | 1214.146 | 934.833 | 472.458 | 827.750 | 675.605 | 247.917 | Museum ceramics stocktake by accession and shelf |
| [AK](cases/confirmation/AK.py) | 2048 | 1731.521 | 1638.792 | 2435.166 | 914.042 | 811.396 | 1609.646 | Relay heat seeding by qualifying time and club |
| [AL](cases/confirmation/AL.py) | All | 1100.167 | 1171.312 | 1088.688 | 965.271 | 815.562 | 1175.292 | Textbook chapter entries by code and print length |
| [AN](cases/confirmation/AN.py) | All | 3838.834 | 3525.751 | 3902.583 | 1448.479 | 1433.875 | 3626.146 | Retail returns by ticket and receipt line |
| [AO](cases/confirmation/AO.py) | All | 1336.979 | 1047.438 | 1338.042 | 1097.021 | 1092.250 | 1061.771 | Solar panel readings by site and panel tag |
| [AP](cases/confirmation/AP.py) | 20 | 994.312 | 851.083 | 374.229 | 635.438 | 523.083 | 168.520 | Farm stand pickup bins by ticket and product |
| [AR](cases/confirmation/AR.py) | All | 461.521 | 730.646 | 458.188 | 809.938 | 687.208 | 725.208 | Bus frequency changes by effective minute and route |
| [AS](cases/confirmation/AS.py) | 40 | 2197.875 | 1808.771 | 1335.438 | 1230.833 | 1466.292 | 826.625 | Art fair stall directory by zone and display name |
| [AT](cases/confirmation/AT.py) | All | 2243.521 | 1799.146 | 2234.979 | 1501.750 | 1786.125 | 1799.667 | Volunteer shift timetable by reporting point |
| [AV](cases/confirmation/AV.py) | 20 | 4127.333 | 3654.062 | 3309.354 | 2255.875 | 2533.792 | 1994.708 | Observatory images by night and star width |
| [AW](cases/confirmation/AW.py) | 409 | 1763.000 | 1346.167 | 1504.917 | 984.354 | 1200.959 | 1350.646 | Door-to-door furniture dispatch by release time and route |
| [AY](cases/confirmation/AY.py) | 1 | 1721.959 | 1131.458 | 863.104 | 762.896 | 913.583 | 567.916 | Bowling season leader with a playoff tiebreak |
| [AZ](cases/confirmation/AZ.py) | All | 1004.812 | 609.021 | 1014.167 | 701.834 | 883.980 | 614.646 | Coastal buoy wave heights by tide cycle |
| [BA](cases/confirmation/BA.py) | 64 | 3891.146 | 3607.625 | 3484.084 | 2261.083 | 2345.396 | 2097.604 | Freight rail consignments by shipper and gross mass |
| [BC](cases/confirmation/BC.py) | All | 1005.875 | 634.958 | 1008.000 | 747.042 | 989.062 | 643.230 | Local camping gear search by pickup time and weight |
| [BD](cases/confirmation/BD.py) | All | 4123.458 | 3787.083 | 4109.854 | 3768.062 | 4106.729 | 3772.354 | Aquarium display cards by tank and rotation slot |
| [BE](cases/confirmation/BE.py) | 1 | 1960.583 | 1654.750 | 1034.646 | 208.146 | 476.750 | 136.270 | Seaside gift shop search highlight |
| [BG](cases/confirmation/BG.py) | 64 | 945.542 | 656.542 | 583.833 | 203.562 | 214.604 | 141.812 | Road repair inspections by district and open defects |
| [BH](cases/confirmation/BH.py) | 2048 | 1228.750 | 821.208 | 2052.937 | 361.625 | 879.375 | 816.958 | Bicycle chainring lots by model and tooth count |
| [BI](cases/confirmation/BI.py) | All | 1485.938 | 1100.583 | 1482.626 | 712.271 | 1391.875 | 1113.250 | Archive files by compound suffix and extraction size |
| [BK](cases/confirmation/BK.py) | All | 1349.521 | 858.354 | 1346.229 | 507.021 | 1206.854 | 855.229 | Offline map tile inventory by zoom sheet and row |
| [BL](cases/confirmation/BL.py) | All | 1785.062 | 1383.417 | 1759.229 | 1093.022 | 1631.312 | 1379.667 | Birdwatching reports by walk and bird name |
| [BN](cases/confirmation/BN.py) | 409 | 1301.499 | 885.438 | 953.729 | 249.312 | 720.146 | 879.417 | Weekend market stall reservations by unloading time |
| [BO](cases/confirmation/BO.py) | All | 1331.562 | 709.854 | 1328.479 | 775.646 | 996.250 | 712.583 | Help articles by weekly readership in one section |
| [BP](cases/confirmation/BP.py) | 40 | 1041.500 | 466.166 | 397.896 | 540.854 | 779.167 | 358.646 | Orchestra rehearsal rooms for one start time |
| [BR](cases/confirmation/BR.py) | All | 1150.938 | 531.271 | 1142.417 | 599.792 | 827.521 | 528.042 | Single-hall motor show booth directory |
| [BS](cases/confirmation/BS.py) | 20 | 863.188 | 394.625 | 357.625 | 466.688 | 680.625 | 325.833 | Board game bronze badges by unlock round |
| [BT](cases/confirmation/BT.py) | 409 | 1906.749 | 1350.167 | 1672.688 | 1420.708 | 1646.979 | 1346.542 | Cabinet rail cuts at one saw setting |
| [BV](cases/confirmation/BV.py) | 1 | 933.958 | 435.458 | 336.604 | 287.666 | 512.854 | 298.521 | Hiking pack availability after a shared restock |
| [BW](cases/confirmation/BW.py) | All | 4058.917 | 3329.896 | 4012.750 | 3425.604 | 3632.104 | 3321.833 | Paper mill reel scanner logs |
| [BX](cases/confirmation/BX.py) | 64 | 1506.625 | 985.500 | 901.417 | 1064.667 | 1276.646 | 865.646 | Print shop paper sizes for a single stock run |
| [BZ](cases/confirmation/BZ.py) | 409 | 1161.792 | 739.021 | 939.563 | 359.541 | 700.771 | 744.896 | Desk lamp finishes by colour code and arm length |
| [CA](cases/confirmation/CA.py) | All | 1031.292 | 705.000 | 1034.812 | 591.480 | 1158.417 | 692.958 | Trainset maintenance cards by scheduled start |
| [CB](cases/confirmation/CB.py) | 1 | 1205.167 | 1124.979 | 851.333 | 229.229 | 204.938 | 126.209 | First marine cargo lot by berth and commodity |
| [CD](cases/confirmation/CD.py) | 64 | 1109.917 | 840.646 | 474.271 | 345.937 | 574.042 | 258.354 | Cartoon shot review queue |
| [CE](cases/confirmation/CE.py) | 2048 | 4200.104 | 3760.749 | 5129.520 | 2029.042 | 2530.125 | 3801.500 | Warehouse bin adjustments by product and unit change |
| [CG](cases/confirmation/CG.py) | 40 | 1058.167 | 679.854 | 409.729 | 316.625 | 537.458 | 211.750 | Campaign level unlocks across four routes |
| [CH](cases/confirmation/CH.py) | All | 872.104 | 758.292 | 872.792 | 720.750 | 1024.375 | 750.292 | Library book holds by active waiting time |
| [CI](cases/confirmation/CI.py) | All | 1009.958 | 617.354 | 1011.083 | 590.979 | 1161.042 | 615.063 | Short-term weather summaries by station and forecast hour |
| [CK](cases/confirmation/CK.py) | 2048 | 2634.146 | 2011.583 | 3164.083 | 1463.104 | 1845.604 | 1996.021 | Wholesale tea blend sell sheet |
| [CL](cases/confirmation/CL.py) | All | 1206.521 | 539.500 | 1203.229 | 612.417 | 909.250 | 547.395 | Ski lift queues by estimate source and wait time |
| [CM](cases/confirmation/CM.py) | 40 | 4327.583 | 3657.291 | 3476.188 | 236.438 | 323.458 | 242.021 | Print spool priority and pickup deadlines |
| [CO](cases/confirmation/CO.py) | All | 1239.312 | 710.708 | 1233.021 | 629.458 | 1029.250 | 715.021 | Public garden path sign print runs |
| [CP](cases/confirmation/CP.py) | 20 | 1460.000 | 829.000 | 637.375 | 214.730 | 346.041 | 187.375 | Toy train sets by car count and coupled length |
| [CQ](cases/confirmation/CQ.py) | 409 | 1098.167 | 568.833 | 760.625 | 465.833 | 615.730 | 562.729 | Walking race checkpoint standings |
| [CS](cases/confirmation/CS.py) | 1 | 1216.208 | 644.583 | 350.375 | 262.792 | 539.395 | 274.312 | Choosing a textile roll by usable width |
| [CT](cases/confirmation/CT.py) | All | 1234.104 | 601.229 | 1228.500 | 606.229 | 949.812 | 579.312 | Stage scenery loading by wave and cart |

### 4,096 rows on 3.15.3

| Code | Request | Pairs | Passes | Heap | Buckets | Runs | DC | Application |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| [B](cases/confirmation/B.py) | 20 | 985.875 | 1105.125 | 933.917 | 421.979 | 218.750 | 108.584 | Book editions by catalogue code |
| [C](cases/confirmation/C.py) | 409 | 2150.042 | 1799.250 | 1983.896 | 952.396 | 744.520 | 1800.667 | Small theatre performance dates and opening times |
| [D](cases/confirmation/D.py) | All | 1009.958 | 707.375 | 1003.520 | 1085.374 | 894.333 | 691.750 | Upholstery workshop repairs by ticket and urgency |
| [F](cases/confirmation/F.py) | All | 1594.500 | 1166.604 | 1624.292 | 1149.771 | 994.875 | 1153.626 | Weather chart readings by minute and station |
| [G](cases/confirmation/G.py) | 64 | 1211.771 | 1009.292 | 525.229 | 903.604 | 704.125 | 246.000 | Album contact sheet by photo session |
| [H](cases/confirmation/H.py) | 2048 | 707.292 | 854.605 | 2233.083 | 554.896 | 368.250 | 843.875 | Six-aisle conveyor loading order |
| [J](cases/confirmation/J.py) | 40 | 4389.751 | 4027.834 | 3626.229 | 880.771 | 681.167 | 215.270 | City guide bike rental docks by map code |
| [K](cases/confirmation/K.py) | All | 500.646 | 540.041 | 498.666 | 845.458 | 573.917 | 538.187 | Bakery oven tickets and pickup slots |
| [L](cases/confirmation/L.py) | All | 1152.479 | 832.875 | 1148.583 | 948.500 | 1321.833 | 833.833 | Spare parts by code and bin stock |
| [N](cases/confirmation/N.py) | 2048 | 1468.792 | 1932.750 | 2864.854 | 885.708 | 951.730 | 1919.667 | Board game editions by category and title |
| [O](cases/confirmation/O.py) | All | 1162.646 | 837.125 | 1163.437 | 955.688 | 1347.875 | 827.479 | Gallery artworks by exhibition slot and frame width |
| [Q](cases/confirmation/Q.py) | All | 505.771 | 393.834 | 506.271 | 663.437 | 832.812 | 392.750 | Courier waypoints by arrival window |
| [R](cases/confirmation/R.py) | All | 4352.458 | 4012.500 | 4358.708 | 4155.438 | 4653.667 | 3979.938 | Knitting patterns by yarn size and required metres |
| [S](cases/confirmation/S.py) | 20 | 1204.250 | 887.667 | 444.916 | 542.188 | 709.542 | 180.062 | Music practice takes by session and missed beats |
| [U](cases/confirmation/U.py) | All | 1675.646 | 1463.417 | 1663.500 | 1488.083 | 1903.104 | 1469.874 | Walking path sign panels by post and destination |
| [V](cases/confirmation/V.py) | 1 | 1716.646 | 1442.458 | 926.896 | 521.812 | 659.958 | 139.125 | Embroidery kit offers for a craft marketplace feature |
| [W](cases/confirmation/W.py) | All | 896.562 | 486.312 | 897.646 | 558.688 | 700.125 | 482.875 | Weekly cinema showtimes by screening day and start time |
| [Y](cases/confirmation/Y.py) | 20 | 924.792 | 588.520 | 414.562 | 247.562 | 439.396 | 161.021 | Factory tool calibration queue by week and fixture |
| [Z](cases/confirmation/Z.py) | 409 | 4755.771 | 4300.562 | 4509.355 | 708.062 | 989.167 | 4339.104 | Conference talks by room and in-person demand |
| [AA](cases/confirmation/AA.py) | All | 1085.146 | 649.730 | 1081.187 | 558.667 | 893.480 | 647.375 | Orchard deliveries by crate size and arrival slot |
| [AC](cases/confirmation/AC.py) | All | 1840.001 | 1391.958 | 1826.521 | 1420.896 | 1567.083 | 1390.062 | Weekday recycling pickups by collection site |
| [AD](cases/confirmation/AD.py) | 64 | 2011.583 | 1538.979 | 1422.396 | 524.542 | 711.167 | 469.604 | Garden seed packet restocking by display season |
| [AF](cases/confirmation/AF.py) | All | 3971.875 | 3613.084 | 3951.354 | 3653.729 | 3837.979 | 3608.563 | 3D print queue by filament and estimated duration |
| [AG](cases/confirmation/AG.py) | 40 | 2150.521 | 1670.604 | 1320.938 | 348.271 | 539.812 | 274.729 | Vintage camera listings by condition and model |
| [AH](cases/confirmation/AH.py) | 1 | 4779.500 | 4624.229 | 3803.771 | 1021.938 | 817.354 | 141.667 | First Markdown diagnostic by file and line |
| [AJ](cases/confirmation/AJ.py) | 64 | 1166.938 | 943.688 | 526.958 | 876.708 | 688.625 | 249.230 | Museum ceramics stocktake by accession and shelf |
| [AK](cases/confirmation/AK.py) | 2048 | 1760.271 | 1674.292 | 2788.916 | 936.354 | 752.375 | 1658.625 | Relay heat seeding by qualifying time and club |
| [AL](cases/confirmation/AL.py) | All | 1039.812 | 1147.292 | 1042.667 | 920.313 | 644.875 | 1141.021 | Textbook chapter entries by code and print length |
| [AN](cases/confirmation/AN.py) | All | 3994.729 | 3744.646 | 4001.479 | 1427.291 | 1282.562 | 3742.834 | Retail returns by ticket and receipt line |
| [AO](cases/confirmation/AO.py) | All | 1308.521 | 1052.396 | 1306.854 | 1084.958 | 927.646 | 1059.042 | Solar panel readings by site and panel tag |
| [AP](cases/confirmation/AP.py) | 20 | 976.105 | 853.250 | 422.541 | 681.646 | 529.021 | 148.042 | Farm stand pickup bins by ticket and product |
| [AR](cases/confirmation/AR.py) | All | 420.687 | 766.104 | 419.729 | 769.855 | 523.875 | 745.417 | Bus frequency changes by effective minute and route |
| [AS](cases/confirmation/AS.py) | 40 | 2208.124 | 1841.833 | 1417.854 | 1291.833 | 1428.125 | 897.937 | Art fair stall directory by zone and display name |
| [AT](cases/confirmation/AT.py) | All | 2163.209 | 1768.750 | 2192.104 | 1484.812 | 1635.958 | 1758.228 | Volunteer shift timetable by reporting point |
| [AV](cases/confirmation/AV.py) | 20 | 4149.958 | 3728.146 | 3500.541 | 2428.146 | 2555.334 | 2132.604 | Observatory images by night and star width |
| [AW](cases/confirmation/AW.py) | 409 | 1789.917 | 1384.979 | 1667.375 | 1035.625 | 1176.751 | 1381.458 | Door-to-door furniture dispatch by release time and route |
| [AY](cases/confirmation/AY.py) | 1 | 1749.666 | 1092.979 | 839.521 | 757.479 | 848.083 | 503.709 | Bowling season leader with a playoff tiebreak |
| [AZ](cases/confirmation/AZ.py) | All | 957.021 | 623.250 | 956.875 | 708.146 | 808.938 | 625.833 | Coastal buoy wave heights by tide cycle |
| [BA](cases/confirmation/BA.py) | 64 | 4022.979 | 3771.396 | 3702.812 | 2385.458 | 2413.812 | 2214.334 | Freight rail consignments by shipper and gross mass |
| [BC](cases/confirmation/BC.py) | All | 990.271 | 663.417 | 997.395 | 762.750 | 913.583 | 666.813 | Local camping gear search by pickup time and weight |
| [BD](cases/confirmation/BD.py) | All | 4090.833 | 3896.291 | 4232.458 | 3997.958 | 4091.021 | 3940.604 | Aquarium display cards by tank and rotation slot |
| [BE](cases/confirmation/BE.py) | 1 | 1953.042 | 1684.000 | 1101.042 | 237.313 | 479.625 | 119.583 | Seaside gift shop search highlight |
| [BG](cases/confirmation/BG.py) | 64 | 909.479 | 662.292 | 624.270 | 233.542 | 219.083 | 127.604 | Road repair inspections by district and open defects |
| [BH](cases/confirmation/BH.py) | 2048 | 1182.229 | 834.167 | 2249.875 | 386.812 | 849.958 | 832.208 | Bicycle chainring lots by model and tooth count |
| [BI](cases/confirmation/BI.py) | All | 1448.479 | 1120.604 | 1471.604 | 741.605 | 1369.334 | 1146.979 | Archive files by compound suffix and extraction size |
| [BK](cases/confirmation/BK.py) | All | 1302.292 | 864.125 | 1308.167 | 530.042 | 1147.542 | 859.583 | Offline map tile inventory by zoom sheet and row |
| [BL](cases/confirmation/BL.py) | All | 1755.771 | 1404.625 | 1744.479 | 1138.624 | 1577.688 | 1392.354 | Birdwatching reports by walk and bird name |
| [BN](cases/confirmation/BN.py) | 409 | 1190.562 | 884.708 | 1035.896 | 282.812 | 726.438 | 879.354 | Weekend market stall reservations by unloading time |
| [BO](cases/confirmation/BO.py) | All | 1318.583 | 710.938 | 1311.396 | 795.604 | 955.729 | 710.250 | Help articles by weekly readership in one section |
| [BP](cases/confirmation/BP.py) | 40 | 1080.708 | 502.542 | 481.104 | 598.770 | 744.354 | 373.333 | Orchestra rehearsal rooms for one start time |
| [BR](cases/confirmation/BR.py) | All | 1146.146 | 559.854 | 1141.646 | 628.625 | 802.417 | 536.708 | Single-hall motor show booth directory |
| [BS](cases/confirmation/BS.py) | 20 | 800.771 | 409.375 | 407.125 | 502.854 | 641.667 | 307.354 | Board game bronze badges by unlock round |
| [BT](cases/confirmation/BT.py) | 409 | 1911.854 | 1429.312 | 1808.938 | 1515.438 | 1661.604 | 1419.708 | Cabinet rail cuts at one saw setting |
| [BV](cases/confirmation/BV.py) | 1 | 898.875 | 445.978 | 366.771 | 325.834 | 469.312 | 285.250 | Hiking pack availability after a shared restock |
| [BW](cases/confirmation/BW.py) | All | 4172.542 | 3561.563 | 4193.124 | 3653.604 | 3815.562 | 3578.250 | Paper mill reel scanner logs |
| [BX](cases/confirmation/BX.py) | 64 | 1507.938 | 1010.625 | 1034.875 | 1105.896 | 1264.376 | 908.770 | Print shop paper sizes for a single stock run |
| [BZ](cases/confirmation/BZ.py) | 409 | 1121.583 | 752.250 | 1038.396 | 393.521 | 696.000 | 766.500 | Desk lamp finishes by colour code and arm length |
| [CA](cases/confirmation/CA.py) | All | 974.833 | 697.188 | 972.125 | 599.875 | 1026.063 | 685.604 | Trainset maintenance cards by scheduled start |
| [CB](cases/confirmation/CB.py) | 1 | 1153.875 | 1148.667 | 913.167 | 240.917 | 207.125 | 108.187 | First marine cargo lot by berth and commodity |
| [CD](cases/confirmation/CD.py) | 64 | 1049.521 | 814.230 | 500.916 | 335.875 | 517.792 | 200.146 | Cartoon shot review queue |
| [CE](cases/confirmation/CE.py) | 2048 | 4377.854 | 3923.417 | 5482.625 | 2116.854 | 2481.084 | 3921.229 | Warehouse bin adjustments by product and unit change |
| [CG](cases/confirmation/CG.py) | 40 | 1054.312 | 702.958 | 498.000 | 381.021 | 582.770 | 203.730 | Campaign level unlocks across four routes |
| [CH](cases/confirmation/CH.py) | All | 868.230 | 752.979 | 867.000 | 726.208 | 845.812 | 747.938 | Library book holds by active waiting time |
| [CI](cases/confirmation/CI.py) | All | 970.750 | 623.042 | 975.896 | 601.645 | 1030.250 | 625.271 | Short-term weather summaries by station and forecast hour |
| [CK](cases/confirmation/CK.py) | 2048 | 2539.541 | 2034.124 | 3501.041 | 1499.021 | 1921.771 | 2010.958 | Wholesale tea blend sell sheet |
| [CL](cases/confirmation/CL.py) | All | 1254.271 | 594.645 | 1231.479 | 680.521 | 919.875 | 595.750 | Ski lift queues by estimate source and wait time |
| [CM](cases/confirmation/CM.py) | 40 | 4447.355 | 3830.250 | 3699.062 | 263.583 | 333.396 | 223.145 | Print spool priority and pickup deadlines |
| [CO](cases/confirmation/CO.py) | All | 1223.188 | 712.730 | 1215.062 | 639.750 | 956.458 | 710.042 | Public garden path sign print runs |
| [CP](cases/confirmation/CP.py) | 20 | 1511.188 | 914.604 | 751.500 | 264.084 | 365.854 | 183.042 | Toy train sets by car count and coupled length |
| [CQ](cases/confirmation/CQ.py) | 409 | 1107.146 | 592.062 | 865.458 | 501.542 | 592.417 | 582.833 | Walking race checkpoint standings |
| [CS](cases/confirmation/CS.py) | 1 | 1211.187 | 670.208 | 378.729 | 312.583 | 528.958 | 262.416 | Choosing a textile roll by usable width |
| [CT](cases/confirmation/CT.py) | All | 1244.833 | 630.417 | 1264.104 | 677.688 | 938.250 | 633.104 | Stage scenery loading by wave and cart |

### 64 rows on 3.13.18

| Code | Request | Pairs | Passes | Heap | Buckets | Runs | DC | Application |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| [B](cases/confirmation/B.py) | 20 | 15.209 | 14.812 | 18.375 | 7.438 | 6.042 | 14.896 | Book editions by catalogue code |
| [C](cases/confirmation/C.py) | 6 | 25.855 | 22.083 | 25.834 | 7.729 | 6.042 | 7.500 | Small theatre performance dates and opening times |
| [D](cases/confirmation/D.py) | All | 7.708 | 5.917 | 7.812 | 11.479 | 11.166 | 5.896 | Upholstery workshop repairs by ticket and urgency |
| [F](cases/confirmation/F.py) | All | 15.000 | 12.312 | 15.104 | 12.083 | 11.875 | 12.438 | Weather chart readings by minute and station |
| [G](cases/confirmation/G.py) | 64 | 9.375 | 6.750 | 9.459 | 13.084 | 12.499 | 6.792 | Album contact sheet by photo session |
| [H](cases/confirmation/H.py) | 32 | 10.729 | 10.750 | 23.042 | 7.708 | 7.167 | 10.729 | Six-aisle conveyor loading order |
| [J](cases/confirmation/J.py) | 1 | 55.583 | 52.542 | 52.062 | 7.688 | 6.292 | 4.021 | City guide bike rental docks by map code |
| [K](cases/confirmation/K.py) | All | 6.188 | 7.021 | 6.229 | 11.271 | 10.709 | 7.188 | Bakery oven tickets and pickup slots |
| [L](cases/confirmation/L.py) | All | 9.834 | 7.021 | 9.834 | 12.416 | 18.584 | 7.271 | Spare parts by code and bin stock |
| [N](cases/confirmation/N.py) | 32 | 19.438 | 18.583 | 30.146 | 12.959 | 15.500 | 18.750 | Board game editions by category and title |
| [O](cases/confirmation/O.py) | All | 9.834 | 6.875 | 9.916 | 12.188 | 18.334 | 6.771 | Gallery artworks by exhibition slot and frame width |
| [Q](cases/confirmation/Q.py) | All | 6.688 | 5.375 | 6.750 | 10.750 | 15.854 | 5.396 | Courier waypoints by arrival window |
| [R](cases/confirmation/R.py) | All | 55.604 | 51.749 | 54.896 | 58.125 | 63.959 | 51.709 | Knitting patterns by yarn size and required metres |
| [S](cases/confirmation/S.py) | 20 | 9.916 | 6.833 | 15.250 | 7.312 | 9.834 | 7.062 | Music practice takes by session and missed beats |
| [U](cases/confirmation/U.py) | All | 15.937 | 14.438 | 15.896 | 19.709 | 25.688 | 14.813 | Walking path sign panels by post and destination |
| [V](cases/confirmation/V.py) | 1 | 18.271 | 16.021 | 14.625 | 5.979 | 6.417 | 4.625 | Embroidery kit offers for a craft marketplace feature |
| [W](cases/confirmation/W.py) | All | 7.521 | 5.958 | 7.542 | 7.104 | 10.959 | 6.000 | Weekly cinema showtimes by screening day and start time |
| [Y](cases/confirmation/Y.py) | 20 | 7.729 | 5.833 | 14.104 | 5.167 | 7.875 | 5.917 | Factory tool calibration queue by week and fixture |
| [Z](cases/confirmation/Z.py) | 6 | 62.334 | 59.834 | 62.104 | 10.896 | 13.167 | 14.271 | Conference talks by room and in-person demand |
| [AA](cases/confirmation/AA.py) | All | 8.000 | 5.958 | 8.041 | 6.958 | 11.875 | 6.000 | Orchard deliveries by crate size and arrival slot |
| [AC](cases/confirmation/AC.py) | All | 18.209 | 16.666 | 18.750 | 17.416 | 20.812 | 16.812 | Weekday recycling pickups by collection site |
| [AD](cases/confirmation/AD.py) | 64 | 22.916 | 20.146 | 22.980 | 20.855 | 25.959 | 20.271 | Garden seed packet restocking by display season |
| [AF](cases/confirmation/AF.py) | All | 53.438 | 50.959 | 52.479 | 51.897 | 56.146 | 51.000 | 3D print queue by filament and estimated duration |
| [AG](cases/confirmation/AG.py) | 1 | 21.104 | 18.625 | 17.729 | 4.833 | 6.021 | 5.084 | Vintage camera listings by condition and model |
| [AH](cases/confirmation/AH.py) | 1 | 61.312 | 58.792 | 57.501 | 8.521 | 6.583 | 4.292 | First Markdown diagnostic by file and line |
| [AJ](cases/confirmation/AJ.py) | 64 | 9.250 | 6.896 | 9.354 | 13.334 | 12.750 | 6.938 | Museum ceramics stocktake by accession and shelf |
| [AK](cases/confirmation/AK.py) | 32 | 18.062 | 17.437 | 27.312 | 10.000 | 8.834 | 17.500 | Relay heat seeding by qualifying time and club |
| [AL](cases/confirmation/AL.py) | All | 15.834 | 15.334 | 15.854 | 13.354 | 12.354 | 15.646 | Textbook chapter entries by code and print length |
| [AN](cases/confirmation/AN.py) | All | 52.417 | 50.333 | 52.209 | 17.770 | 17.875 | 50.396 | Retail returns by ticket and receipt line |
| [AO](cases/confirmation/AO.py) | All | 12.354 | 11.042 | 12.562 | 12.375 | 12.583 | 11.104 | Solar panel readings by site and panel tag |
| [AP](cases/confirmation/AP.py) | 20 | 7.896 | 7.000 | 13.979 | 7.834 | 7.063 | 6.958 | Farm stand pickup bins by ticket and product |
| [AR](cases/confirmation/AR.py) | All | 6.208 | 5.979 | 6.250 | 10.625 | 10.375 | 6.000 | Bus frequency changes by effective minute and route |
| [AS](cases/confirmation/AS.py) | 1 | 20.812 | 18.355 | 17.688 | 12.979 | 15.021 | 12.542 | Art fair stall directory by zone and display name |
| [AT](cases/confirmation/AT.py) | All | 25.125 | 22.916 | 25.209 | 20.105 | 22.916 | 22.812 | Volunteer shift timetable by reporting point |
| [AV](cases/confirmation/AV.py) | 20 | 52.041 | 49.021 | 58.646 | 32.729 | 34.834 | 49.146 | Observatory images by night and star width |
| [AW](cases/confirmation/AW.py) | 6 | 17.167 | 14.979 | 18.500 | 11.625 | 13.875 | 14.063 | Door-to-door furniture dispatch by release time and route |
| [AY](cases/confirmation/AY.py) | 1 | 16.750 | 12.729 | 13.604 | 10.979 | 12.791 | 10.416 | Bowling season leader with a playoff tiebreak |
| [AZ](cases/confirmation/AZ.py) | All | 8.250 | 5.958 | 8.312 | 8.500 | 11.000 | 5.979 | Coastal buoy wave heights by tide cycle |
| [BA](cases/confirmation/BA.py) | 64 | 55.646 | 53.126 | 55.437 | 41.771 | 43.938 | 53.208 | Freight rail consignments by shipper and gross mass |
| [BC](cases/confirmation/BC.py) | All | 8.250 | 6.229 | 8.271 | 8.812 | 11.874 | 6.271 | Local camping gear search by pickup time and weight |
| [BD](cases/confirmation/BD.py) | All | 57.625 | 53.874 | 57.604 | 55.291 | 59.208 | 53.916 | Aquarium display cards by tank and rotation slot |
| [BE](cases/confirmation/BE.py) | 1 | 20.230 | 16.667 | 16.500 | 15.521 | 18.959 | 16.646 | Seaside gift shop search highlight |
| [BG](cases/confirmation/BG.py) | 64 | 10.916 | 8.938 | 11.000 | 9.604 | 13.333 | 8.959 | Road repair inspections by district and open defects |
| [BH](cases/confirmation/BH.py) | 32 | 8.666 | 5.021 | 17.292 | 6.375 | 9.584 | 5.125 | Bicycle chainring lots by model and tooth count |
| [BI](cases/confirmation/BI.py) | All | 12.417 | 10.125 | 12.458 | 10.375 | 14.979 | 10.021 | Archive files by compound suffix and extraction size |
| [BK](cases/confirmation/BK.py) | All | 8.521 | 5.292 | 8.625 | 6.792 | 11.541 | 5.292 | Offline map tile inventory by zoom sheet and row |
| [BL](cases/confirmation/BL.py) | All | 18.416 | 13.771 | 18.063 | 15.563 | 18.896 | 13.917 | Birdwatching reports by walk and bird name |
| [BN](cases/confirmation/BN.py) | 6 | 9.084 | 6.792 | 9.438 | 5.354 | 9.021 | 8.250 | Weekend market stall reservations by unloading time |
| [BO](cases/confirmation/BO.py) | All | 13.021 | 8.438 | 13.000 | 10.000 | 13.209 | 8.604 | Help articles by weekly readership in one section |
| [BP](cases/confirmation/BP.py) | 1 | 9.104 | 4.729 | 5.708 | 5.167 | 8.750 | 6.271 | Orchestra rehearsal rooms for one start time |
| [BR](cases/confirmation/BR.py) | All | 8.646 | 4.958 | 8.542 | 6.313 | 9.459 | 4.917 | Single-hall motor show booth directory |
| [BS](cases/confirmation/BS.py) | 20 | 8.625 | 4.708 | 14.542 | 6.271 | 9.833 | 4.812 | Board game bronze badges by unlock round |
| [BT](cases/confirmation/BT.py) | 6 | 21.020 | 17.084 | 21.167 | 18.209 | 22.208 | 20.896 | Cabinet rail cuts at one saw setting |
| [BV](cases/confirmation/BV.py) | 1 | 9.000 | 4.812 | 5.709 | 5.292 | 8.833 | 6.292 | Hiking pack availability after a shared restock |
| [BW](cases/confirmation/BW.py) | All | 52.896 | 48.250 | 52.666 | 49.980 | 53.270 | 48.354 | Paper mill reel scanner logs |
| [BX](cases/confirmation/BX.py) | 64 | 16.875 | 11.479 | 16.938 | 13.354 | 16.729 | 11.541 | Print shop paper sizes for a single stock run |
| [BZ](cases/confirmation/BZ.py) | 6 | 9.416 | 7.500 | 9.959 | 4.875 | 7.000 | 8.354 | Desk lamp finishes by colour code and arm length |
| [CA](cases/confirmation/CA.py) | All | 7.542 | 6.146 | 7.583 | 8.292 | 13.959 | 6.125 | Trainset maintenance cards by scheduled start |
| [CB](cases/confirmation/CB.py) | 1 | 15.146 | 14.604 | 13.500 | 4.458 | 4.354 | 4.000 | First marine cargo lot by berth and commodity |
| [CD](cases/confirmation/CD.py) | 64 | 9.166 | 7.292 | 9.166 | 9.604 | 15.771 | 7.396 | Cartoon shot review queue |
| [CE](cases/confirmation/CE.py) | 32 | 56.541 | 52.750 | 65.021 | 29.917 | 33.874 | 52.584 | Warehouse bin adjustments by product and unit change |
| [CG](cases/confirmation/CG.py) | 1 | 7.625 | 5.771 | 5.667 | 4.021 | 5.000 | 3.771 | Campaign level unlocks across four routes |
| [CH](cases/confirmation/CH.py) | All | 11.438 | 8.917 | 11.542 | 11.313 | 15.562 | 8.896 | Library book holds by active waiting time |
| [CI](cases/confirmation/CI.py) | All | 7.667 | 5.667 | 7.750 | 8.459 | 14.291 | 5.812 | Short-term weather summaries by station and forecast hour |
| [CK](cases/confirmation/CK.py) | 32 | 30.688 | 27.916 | 39.270 | 23.750 | 28.105 | 27.625 | Wholesale tea blend sell sheet |
| [CL](cases/confirmation/CL.py) | All | 9.208 | 5.250 | 9.208 | 7.000 | 11.417 | 5.229 | Ski lift queues by estimate source and wait time |
| [CM](cases/confirmation/CM.py) | 1 | 57.855 | 53.291 | 54.270 | 3.624 | 4.084 | 4.208 | Print spool priority and pickup deadlines |
| [CO](cases/confirmation/CO.py) | All | 9.354 | 6.750 | 9.334 | 7.167 | 12.271 | 6.729 | Public garden path sign print runs |
| [CP](cases/confirmation/CP.py) | 20 | 13.188 | 9.125 | 19.334 | 9.979 | 14.021 | 9.125 | Toy train sets by car count and coupled length |
| [CQ](cases/confirmation/CQ.py) | 6 | 8.854 | 5.375 | 8.979 | 5.563 | 7.708 | 7.854 | Walking race checkpoint standings |
| [CS](cases/confirmation/CS.py) | 1 | 8.813 | 5.854 | 6.000 | 5.000 | 8.271 | 5.500 | Choosing a textile roll by usable width |
| [CT](cases/confirmation/CT.py) | All | 9.021 | 5.250 | 9.062 | 7.000 | 11.791 | 5.333 | Stage scenery loading by wave and cart |

### 64 rows on 3.15.3

| Code | Request | Pairs | Passes | Heap | Buckets | Runs | DC | Application |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| [B](cases/confirmation/B.py) | 20 | 15.562 | 14.875 | 19.354 | 7.396 | 5.042 | 15.041 | Book editions by catalogue code |
| [C](cases/confirmation/C.py) | 6 | 25.584 | 21.146 | 25.438 | 7.875 | 5.875 | 6.833 | Small theatre performance dates and opening times |
| [D](cases/confirmation/D.py) | All | 9.000 | 6.125 | 9.104 | 11.438 | 9.208 | 6.104 | Upholstery workshop repairs by ticket and urgency |
| [F](cases/confirmation/F.py) | All | 17.833 | 13.709 | 18.000 | 12.916 | 10.334 | 14.084 | Weather chart readings by minute and station |
| [G](cases/confirmation/G.py) | 64 | 10.604 | 7.125 | 11.062 | 13.208 | 10.646 | 7.146 | Album contact sheet by photo session |
| [H](cases/confirmation/H.py) | 32 | 10.875 | 10.062 | 25.229 | 7.500 | 5.708 | 10.104 | Six-aisle conveyor loading order |
| [J](cases/confirmation/J.py) | 1 | 58.417 | 54.750 | 54.126 | 7.708 | 5.750 | 3.667 | City guide bike rental docks by map code |
| [K](cases/confirmation/K.py) | All | 6.667 | 7.083 | 6.688 | 10.479 | 8.146 | 7.125 | Bakery oven tickets and pickup slots |
| [L](cases/confirmation/L.py) | All | 10.562 | 7.229 | 10.541 | 12.125 | 15.624 | 7.250 | Spare parts by code and bin stock |
| [N](cases/confirmation/N.py) | 32 | 21.875 | 20.063 | 35.166 | 13.916 | 14.854 | 19.854 | Board game editions by category and title |
| [O](cases/confirmation/O.py) | All | 10.626 | 6.958 | 10.666 | 12.312 | 15.396 | 7.042 | Gallery artworks by exhibition slot and frame width |
| [Q](cases/confirmation/Q.py) | All | 7.771 | 5.771 | 7.792 | 10.771 | 13.251 | 5.791 | Courier waypoints by arrival window |
| [R](cases/confirmation/R.py) | All | 58.895 | 55.188 | 58.541 | 62.834 | 67.521 | 56.271 | Knitting patterns by yarn size and required metres |
| [S](cases/confirmation/S.py) | 20 | 10.541 | 7.208 | 17.062 | 7.458 | 9.084 | 7.292 | Music practice takes by session and missed beats |
| [U](cases/confirmation/U.py) | All | 17.645 | 15.479 | 17.459 | 20.209 | 23.438 | 15.521 | Walking path sign panels by post and destination |
| [V](cases/confirmation/V.py) | 1 | 18.896 | 15.333 | 14.979 | 6.250 | 6.375 | 4.417 | Embroidery kit offers for a craft marketplace feature |
| [W](cases/confirmation/W.py) | All | 9.167 | 6.583 | 9.271 | 7.708 | 9.979 | 6.604 | Weekly cinema showtimes by screening day and start time |
| [Y](cases/confirmation/Y.py) | 20 | 8.896 | 6.104 | 16.000 | 5.542 | 7.250 | 6.146 | Factory tool calibration queue by week and fixture |
| [Z](cases/confirmation/Z.py) | 6 | 64.854 | 62.230 | 64.604 | 11.521 | 13.416 | 13.833 | Conference talks by room and in-person demand |
| [AA](cases/confirmation/AA.py) | All | 9.375 | 6.313 | 9.375 | 7.459 | 10.604 | 6.333 | Orchard deliveries by crate size and arrival slot |
| [AC](cases/confirmation/AC.py) | All | 19.980 | 17.230 | 20.250 | 17.708 | 19.895 | 17.438 | Weekday recycling pickups by collection site |
| [AD](cases/confirmation/AD.py) | 64 | 23.875 | 20.166 | 24.062 | 21.166 | 24.479 | 20.270 | Garden seed packet restocking by display season |
| [AF](cases/confirmation/AF.py) | All | 56.938 | 54.875 | 56.834 | 55.770 | 58.584 | 54.834 | 3D print queue by filament and estimated duration |
| [AG](cases/confirmation/AG.py) | 1 | 22.208 | 20.021 | 18.729 | 5.292 | 6.104 | 4.791 | Vintage camera listings by condition and model |
| [AH](cases/confirmation/AH.py) | 1 | 64.000 | 61.562 | 59.084 | 9.125 | 6.583 | 4.125 | First Markdown diagnostic by file and line |
| [AJ](cases/confirmation/AJ.py) | 64 | 10.104 | 7.083 | 10.125 | 12.854 | 10.500 | 7.167 | Museum ceramics stocktake by accession and shelf |
| [AK](cases/confirmation/AK.py) | 32 | 20.105 | 18.562 | 31.395 | 10.271 | 7.938 | 18.500 | Relay heat seeding by qualifying time and club |
| [AL](cases/confirmation/AL.py) | All | 16.166 | 14.896 | 16.291 | 12.896 | 9.792 | 14.917 | Textbook chapter entries by code and print length |
| [AN](cases/confirmation/AN.py) | All | 56.417 | 53.188 | 56.250 | 17.480 | 15.542 | 53.105 | Retail returns by ticket and receipt line |
| [AO](cases/confirmation/AO.py) | All | 13.458 | 11.229 | 13.729 | 11.938 | 9.959 | 11.354 | Solar panel readings by site and panel tag |
| [AP](cases/confirmation/AP.py) | 20 | 8.916 | 7.083 | 16.375 | 7.979 | 6.167 | 7.062 | Farm stand pickup bins by ticket and product |
| [AR](cases/confirmation/AR.py) | All | 7.021 | 6.333 | 7.167 | 10.375 | 7.875 | 6.271 | Bus frequency changes by effective minute and route |
| [AS](cases/confirmation/AS.py) | 1 | 25.666 | 22.542 | 21.938 | 15.917 | 17.104 | 14.562 | Art fair stall directory by zone and display name |
| [AT](cases/confirmation/AT.py) | All | 25.459 | 21.938 | 25.645 | 19.417 | 20.416 | 21.792 | Volunteer shift timetable by reporting point |
| [AV](cases/confirmation/AV.py) | 20 | 56.751 | 52.605 | 63.833 | 35.562 | 36.000 | 52.666 | Observatory images by night and star width |
| [AW](cases/confirmation/AW.py) | 6 | 19.333 | 15.771 | 21.291 | 12.688 | 13.709 | 14.396 | Door-to-door furniture dispatch by release time and route |
| [AY](cases/confirmation/AY.py) | 1 | 17.521 | 11.542 | 13.375 | 10.583 | 11.104 | 8.979 | Bowling season leader with a playoff tiebreak |
| [AZ](cases/confirmation/AZ.py) | All | 9.250 | 6.208 | 9.354 | 8.688 | 9.438 | 6.167 | Coastal buoy wave heights by tide cycle |
| [BA](cases/confirmation/BA.py) | 64 | 58.604 | 54.833 | 58.625 | 43.270 | 43.750 | 54.771 | Freight rail consignments by shipper and gross mass |
| [BC](cases/confirmation/BC.py) | All | 10.250 | 6.792 | 10.208 | 9.416 | 10.375 | 6.833 | Local camping gear search by pickup time and weight |
| [BD](cases/confirmation/BD.py) | All | 61.605 | 56.834 | 61.729 | 59.124 | 60.666 | 56.812 | Aquarium display cards by tank and rotation slot |
| [BE](cases/confirmation/BE.py) | 1 | 22.438 | 17.042 | 18.395 | 16.750 | 18.688 | 16.666 | Seaside gift shop search highlight |
| [BG](cases/confirmation/BG.py) | 64 | 12.459 | 9.062 | 12.334 | 10.334 | 12.083 | 9.229 | Road repair inspections by district and open defects |
| [BH](cases/confirmation/BH.py) | 32 | 9.500 | 5.271 | 19.375 | 6.792 | 8.854 | 5.250 | Bicycle chainring lots by model and tooth count |
| [BI](cases/confirmation/BI.py) | All | 12.729 | 9.562 | 12.812 | 10.000 | 13.312 | 9.542 | Archive files by compound suffix and extraction size |
| [BK](cases/confirmation/BK.py) | All | 9.354 | 5.208 | 9.459 | 7.125 | 10.562 | 5.250 | Offline map tile inventory by zoom sheet and row |
| [BL](cases/confirmation/BL.py) | All | 20.438 | 14.667 | 20.062 | 16.646 | 18.563 | 14.771 | Birdwatching reports by walk and bird name |
| [BN](cases/confirmation/BN.py) | 6 | 9.833 | 6.812 | 10.312 | 6.000 | 8.521 | 8.021 | Weekend market stall reservations by unloading time |
| [BO](cases/confirmation/BO.py) | All | 13.459 | 7.938 | 13.459 | 9.604 | 11.666 | 7.958 | Help articles by weekly readership in one section |
| [BP](cases/confirmation/BP.py) | 1 | 11.041 | 5.250 | 6.542 | 5.958 | 8.041 | 5.792 | Orchestra rehearsal rooms for one start time |
| [BR](cases/confirmation/BR.py) | All | 9.771 | 5.146 | 9.729 | 6.812 | 8.750 | 5.125 | Single-hall motor show booth directory |
| [BS](cases/confirmation/BS.py) | 20 | 9.729 | 5.021 | 16.834 | 6.812 | 8.584 | 5.042 | Board game bronze badges by unlock round |
| [BT](cases/confirmation/BT.py) | 6 | 23.771 | 18.333 | 24.187 | 20.291 | 22.125 | 22.355 | Cabinet rail cuts at one saw setting |
| [BV](cases/confirmation/BV.py) | 1 | 10.229 | 4.958 | 6.229 | 5.812 | 7.667 | 5.604 | Hiking pack availability after a shared restock |
| [BW](cases/confirmation/BW.py) | All | 56.895 | 52.375 | 57.000 | 54.187 | 56.291 | 52.229 | Paper mill reel scanner logs |
| [BX](cases/confirmation/BX.py) | 64 | 18.479 | 12.250 | 18.542 | 14.166 | 16.062 | 12.209 | Print shop paper sizes for a single stock run |
| [BZ](cases/confirmation/BZ.py) | 6 | 10.021 | 7.208 | 11.104 | 5.354 | 6.792 | 7.979 | Desk lamp finishes by colour code and arm length |
| [CA](cases/confirmation/CA.py) | All | 8.541 | 6.292 | 8.583 | 8.479 | 11.709 | 6.312 | Trainset maintenance cards by scheduled start |
| [CB](cases/confirmation/CB.py) | 1 | 16.771 | 15.584 | 14.876 | 4.875 | 4.334 | 3.438 | First marine cargo lot by berth and commodity |
| [CD](cases/confirmation/CD.py) | 64 | 9.771 | 6.979 | 9.854 | 9.208 | 12.624 | 7.042 | Cartoon shot review queue |
| [CE](cases/confirmation/CE.py) | 32 | 58.875 | 55.021 | 70.105 | 31.438 | 34.020 | 55.000 | Warehouse bin adjustments by product and unit change |
| [CG](cases/confirmation/CG.py) | 1 | 8.771 | 6.000 | 6.188 | 4.458 | 4.979 | 3.229 | Campaign level unlocks across four routes |
| [CH](cases/confirmation/CH.py) | All | 12.271 | 8.417 | 12.416 | 11.083 | 12.791 | 8.416 | Library book holds by active waiting time |
| [CI](cases/confirmation/CI.py) | All | 8.771 | 6.021 | 8.833 | 8.771 | 11.917 | 5.979 | Short-term weather summaries by station and forecast hour |
| [CK](cases/confirmation/CK.py) | 32 | 29.584 | 24.521 | 40.750 | 21.625 | 24.479 | 24.979 | Wholesale tea blend sell sheet |
| [CL](cases/confirmation/CL.py) | All | 10.729 | 5.583 | 10.771 | 7.646 | 10.271 | 5.500 | Ski lift queues by estimate source and wait time |
| [CM](cases/confirmation/CM.py) | 1 | 60.396 | 55.666 | 56.167 | 3.854 | 4.104 | 3.250 | Print spool priority and pickup deadlines |
| [CO](cases/confirmation/CO.py) | All | 10.500 | 6.771 | 10.584 | 7.583 | 11.146 | 6.792 | Public garden path sign print runs |
| [CP](cases/confirmation/CP.py) | 20 | 15.292 | 9.438 | 22.666 | 10.458 | 13.041 | 9.521 | Toy train sets by car count and coupled length |
| [CQ](cases/confirmation/CQ.py) | 6 | 10.021 | 5.646 | 9.771 | 5.896 | 6.854 | 7.125 | Walking race checkpoint standings |
| [CS](cases/confirmation/CS.py) | 1 | 10.291 | 6.271 | 6.333 | 5.500 | 7.583 | 5.000 | Choosing a textile roll by usable width |
| [CT](cases/confirmation/CT.py) | All | 10.250 | 5.667 | 10.292 | 7.583 | 10.688 | 5.667 | Stage scenery loading by wave and cart |
