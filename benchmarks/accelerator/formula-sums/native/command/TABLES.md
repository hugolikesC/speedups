# Full comparison for Packet 1.3

[Plan](../WHOLE.md) · [Earlier jobs](EARLIER.md) · [Raw observations](measurements) · [Audit](audit.py)

All ratios divide the sum of control medians by the sum of Packet 1.3 medians. A larger ratio favors Packet. Times are in milliseconds. W/T/L counts individual median wins, ties and losses for Packet. The minimum is the lowest individual ratio and its job label. A pass reuses no answers. Each pass has 24 planning questions with six questions per arithmetic family.

## First call on 24 questions

The general tool reads the formula and parameters. The three Python comparisons and the two compiled comparisons all have separate launches. In memory, both compiled calculations use the same time source and caller. The Python interpreter and imports are ready. A gain requires 1.10× in both passes before rounding.

| Python | Boundary | Size | Control | Pass 1 | Pass 2 | Gain |
| --- | --- | --- | --- | ---: | ---: | --- |
| 3.13.18 | launch | small | Python loop | 4.6903× | 4.5172× | Yes |
| 3.13.18 | launch | small | Python formula | 4.7354× | 4.6627× | Yes |
| 3.13.18 | launch | small | Python tailored | 4.7521× | 4.5477× | Yes |
| 3.13.18 | launch | small | Go tailored | 1.0407× | 1.0089× | No |
| 3.13.18 | launch | medium | Python loop | 6.8590× | 6.6225× | Yes |
| 3.13.18 | launch | medium | Python formula | 4.6598× | 4.4576× | Yes |
| 3.13.18 | launch | medium | Python tailored | 4.5893× | 4.3491× | Yes |
| 3.13.18 | launch | medium | Go tailored | 1.0289× | 1.0700× | No |
| 3.13.18 | launch | large | Python loop | 14.6814× | 16.7967× | Yes |
| 3.13.18 | launch | large | Python formula | 4.3928× | 4.5451× | Yes |
| 3.13.18 | launch | large | Python tailored | 4.2934× | 4.6434× | Yes |
| 3.13.18 | launch | large | Go tailored | 1.0490× | 1.1056× | No |
| 3.13.18 | call | small | Python loop | 0.4183× | 0.4906× | No |
| 3.13.18 | call | small | Python formula | 12.5194× | 12.0000× | Yes |
| 3.13.18 | call | small | Python tailored | 0.4408× | 0.5576× | No |
| 3.13.18 | call | small | Go tailored | 0.0730× | 0.0738× | No |
| 3.13.18 | call | medium | Python loop | 1914.7888× | 1657.3143× | Yes |
| 3.13.18 | call | medium | Python formula | 6.1340× | 6.3984× | Yes |
| 3.13.18 | call | medium | Python tailored | 0.4087× | 0.4008× | No |
| 3.13.18 | call | medium | Go tailored | 0.0547× | 0.0490× | No |
| 3.13.18 | call | large | Python loop | 10548.5395× | 7523.7027× | Yes |
| 3.13.18 | call | large | Python formula | 6.8940× | 6.3146× | Yes |
| 3.13.18 | call | large | Python tailored | 0.4584× | 0.3993× | No |
| 3.13.18 | call | large | Go tailored | 0.0984× | 0.0502× | No |
| 3.15.3 | launch | small | Python loop | 4.1557× | 3.9916× | Yes |
| 3.15.3 | launch | small | Python formula | 4.1941× | 4.0527× | Yes |
| 3.15.3 | launch | small | Python tailored | 4.2499× | 4.1722× | Yes |
| 3.15.3 | launch | small | Go tailored | 1.0883× | 1.0109× | No |
| 3.15.3 | launch | medium | Python loop | 6.2987× | 5.9028× | Yes |
| 3.15.3 | launch | medium | Python formula | 4.4121× | 4.2722× | Yes |
| 3.15.3 | launch | medium | Python tailored | 4.3606× | 4.1644× | Yes |
| 3.15.3 | launch | medium | Go tailored | 1.0779× | 1.0464× | No |
| 3.15.3 | launch | large | Python loop | 11.8832× | 13.2032× | Yes |
| 3.15.3 | launch | large | Python formula | 3.4582× | 3.9342× | Yes |
| 3.15.3 | launch | large | Python tailored | 3.4960× | 3.8469× | Yes |
| 3.15.3 | launch | large | Go tailored | 0.9228× | 1.0326× | No |
| 3.15.3 | call | small | Python loop | 0.5122× | 0.6107× | No |
| 3.15.3 | call | small | Python formula | 11.9303× | 11.2221× | Yes |
| 3.15.3 | call | small | Python tailored | 0.4693× | 0.5686× | No |
| 3.15.3 | call | small | Go tailored | 0.0912× | 0.0765× | No |
| 3.15.3 | call | medium | Python loop | 1653.7372× | 1624.9459× | Yes |
| 3.15.3 | call | medium | Python formula | 6.1275× | 5.4236× | Yes |
| 3.15.3 | call | medium | Python tailored | 0.4161× | 0.3781× | No |
| 3.15.3 | call | medium | Go tailored | 0.0465× | 0.0440× | No |
| 3.15.3 | call | large | Python loop | 8888.8702× | 7823.8324× | Yes |
| 3.15.3 | call | large | Python formula | 6.7733× | 5.1740× | Yes |
| 3.15.3 | call | large | Python tailored | 0.4605× | 0.3706× | No |
| 3.15.3 | call | large | Go tailored | 0.0597× | 0.0507× | No |

## Earlier operations

Same input bytes and answers as the earlier release. Each row compares five blocks on each job. A positive time change means the new version took longer. Legacy includes one request or a packet of earlier jobs.

| Group | Pass | Jobs | 1.2 ms | 1.3 ms | Ratio | W/T/L | Minimum | Change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| legacy | 1 | 48 | 493.04397 | 468.53087 | 1.0523× | 41/0/7 | 0.9356× (BO-32) | -4.97% |
| legacy | 2 | 48 | 443.37500 | 420.43262 | 1.0546× | 41/0/7 | 0.7360× (BY-32) | -5.17% |
| grid | 1 | 72 | 643.56229 | 617.50825 | 1.0422× | 56/0/16 | 0.8356× (CO-640) | -4.05% |
| grid | 2 | 72 | 668.19162 | 637.46054 | 1.0482× | 61/0/11 | 0.8989× (CR-3) | -4.60% |
| paired | 1 | 72 | 670.02192 | 637.29300 | 1.0514× | 64/0/8 | 0.9533× (AN-8) | -4.88% |
| paired | 2 | 72 | 663.43417 | 638.35496 | 1.0393× | 66/0/6 | 0.8936× (AA-200000) | -3.78% |

## From process launch to exit

| Python | Pass | Size | Family | Control | Control ms | Packet ms | Ratio | W/T/L | Minimum |
| --- | ---: | --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| 3.13.18 | 1 | small | All | Python loop | 992.53100 | 211.61575 | 4.6903× | 24/0/0 | 3.9150× (AY) |
| 3.13.18 | 2 | small | All | Python loop | 970.97346 | 214.94883 | 4.5172× | 24/0/0 | 2.8646× (AS) |
| 3.13.18 | 1 | small | All | Python formula | 1002.08737 | 211.61575 | 4.7354× | 24/0/0 | 4.1115× (AY) |
| 3.13.18 | 2 | small | All | Python formula | 1002.24708 | 214.94883 | 4.6627× | 24/0/0 | 3.0452× (AS) |
| 3.13.18 | 1 | small | All | Python tailored | 1005.61483 | 211.61575 | 4.7521× | 24/0/0 | 4.2388× (AY) |
| 3.13.18 | 2 | small | All | Python tailored | 977.52925 | 214.94883 | 4.5477× | 24/0/0 | 3.1878× (AS) |
| 3.13.18 | 1 | small | All | Go tailored | 220.23462 | 211.61575 | 1.0407× | 16/0/8 | 0.9242× (AA) |
| 3.13.18 | 2 | small | All | Go tailored | 216.86212 | 214.94883 | 1.0089× | 16/0/8 | 0.6256× (AS) |
| 3.13.18 | 1 | small | rate | Python loop | 244.55629 | 53.64933 | 4.5584× | 6/0/0 | 4.3251× (AA) |
| 3.13.18 | 2 | small | rate | Python loop | 232.73150 | 52.19075 | 4.4592× | 6/0/0 | 4.0501× (R) |
| 3.13.18 | 1 | small | rate | Python formula | 254.03908 | 53.64933 | 4.7352× | 6/0/0 | 4.3243× (AA) |
| 3.13.18 | 2 | small | rate | Python formula | 234.69979 | 52.19075 | 4.4970× | 6/0/0 | 3.9579× (D) |
| 3.13.18 | 1 | small | rate | Python tailored | 249.54963 | 53.64933 | 4.6515× | 6/0/0 | 4.4958× (AA) |
| 3.13.18 | 2 | small | rate | Python tailored | 242.94542 | 52.19075 | 4.6550× | 6/0/0 | 4.1702× (D) |
| 3.13.18 | 1 | small | rate | Go tailored | 55.57246 | 53.64933 | 1.0358× | 4/0/2 | 0.9242× (AA) |
| 3.13.18 | 2 | small | rate | Go tailored | 50.39925 | 52.19075 | 0.9657× | 2/0/4 | 0.9019× (D) |
| 3.13.18 | 1 | small | rounded | Python loop | 244.17296 | 53.28221 | 4.5826× | 6/0/0 | 3.9150× (AY) |
| 3.13.18 | 2 | small | rounded | Python loop | 246.81121 | 60.60146 | 4.0727× | 6/0/0 | 2.8646× (AS) |
| 3.13.18 | 1 | small | rounded | Python formula | 247.00575 | 53.28221 | 4.6358× | 6/0/0 | 4.1115× (AY) |
| 3.13.18 | 2 | small | rounded | Python formula | 255.91525 | 60.60146 | 4.2229× | 6/0/0 | 3.0452× (AS) |
| 3.13.18 | 1 | small | rounded | Python tailored | 250.56896 | 53.28221 | 4.7027× | 6/0/0 | 4.2388× (AY) |
| 3.13.18 | 2 | small | rounded | Python tailored | 246.53592 | 60.60146 | 4.0682× | 6/0/0 | 3.1878× (AS) |
| 3.13.18 | 1 | small | rounded | Go tailored | 54.39421 | 53.28221 | 1.0209× | 5/0/1 | 0.9367× (AY) |
| 3.13.18 | 2 | small | rounded | Go tailored | 55.80621 | 60.60146 | 0.9209× | 4/0/2 | 0.6256× (AS) |
| 3.13.18 | 1 | small | paired | Python loop | 253.49825 | 52.11388 | 4.8643× | 6/0/0 | 4.5077× (BQ) |
| 3.13.18 | 2 | small | paired | Python loop | 250.35483 | 51.00625 | 4.9083× | 6/0/0 | 3.7136× (BU) |
| 3.13.18 | 1 | small | paired | Python formula | 248.02704 | 52.11388 | 4.7593× | 6/0/0 | 4.5388× (BT) |
| 3.13.18 | 2 | small | paired | Python formula | 250.93529 | 51.00625 | 4.9197× | 6/0/0 | 4.2389× (BU) |
| 3.13.18 | 1 | small | paired | Python tailored | 248.34787 | 52.11388 | 4.7655× | 6/0/0 | 4.4480× (BQ) |
| 3.13.18 | 2 | small | paired | Python tailored | 245.28113 | 51.00625 | 4.8088× | 6/0/0 | 4.0655× (BU) |
| 3.13.18 | 1 | small | paired | Go tailored | 53.64088 | 52.11388 | 1.0293× | 3/0/3 | 0.9246× (BJ) |
| 3.13.18 | 2 | small | paired | Go tailored | 51.36083 | 51.00625 | 1.0070× | 4/0/2 | 0.8295× (BU) |
| 3.13.18 | 1 | small | grid | Python loop | 250.30350 | 52.57033 | 4.7613× | 6/0/0 | 4.5389× (BW) |
| 3.13.18 | 2 | small | grid | Python loop | 241.07592 | 51.15038 | 4.7131× | 6/0/0 | 3.8612× (CI) |
| 3.13.18 | 1 | small | grid | Python formula | 253.01550 | 52.57033 | 4.8129× | 6/0/0 | 4.5642× (CO) |
| 3.13.18 | 2 | small | grid | Python formula | 260.69675 | 51.15038 | 5.0967× | 6/0/0 | 4.1947× (CI) |
| 3.13.18 | 1 | small | grid | Python tailored | 257.14837 | 52.57033 | 4.8915× | 6/0/0 | 4.6377× (BW) |
| 3.13.18 | 2 | small | grid | Python tailored | 242.76679 | 51.15038 | 4.7461× | 6/0/0 | 4.3954× (CR) |
| 3.13.18 | 1 | small | grid | Go tailored | 56.62708 | 52.57033 | 1.0772× | 4/0/2 | 0.9851× (BW) |
| 3.13.18 | 2 | small | grid | Go tailored | 59.29583 | 51.15038 | 1.1592× | 6/0/0 | 1.0051× (CO) |
| 3.13.18 | 1 | medium | All | Python loop | 1515.34083 | 220.92588 | 6.8590× | 24/0/0 | 5.4758× (BQ) |
| 3.13.18 | 2 | medium | All | Python loop | 1495.57138 | 225.83108 | 6.6225× | 24/0/0 | 5.4414× (AY) |
| 3.13.18 | 1 | medium | All | Python formula | 1029.47300 | 220.92588 | 4.6598× | 24/0/0 | 4.2159× (BD) |
| 3.13.18 | 2 | medium | All | Python formula | 1006.66579 | 225.83108 | 4.4576× | 24/0/0 | 3.3056× (BU) |
| 3.13.18 | 1 | medium | All | Python tailored | 1013.90071 | 220.92588 | 4.5893× | 24/0/0 | 4.2642× (CI) |
| 3.13.18 | 2 | medium | All | Python tailored | 982.17142 | 225.83108 | 4.3491× | 24/0/0 | 3.1510× (BU) |
| 3.13.18 | 1 | medium | All | Go tailored | 227.29996 | 220.92588 | 1.0289× | 17/0/7 | 0.9223× (BO) |
| 3.13.18 | 2 | medium | All | Go tailored | 241.64404 | 225.83108 | 1.0700× | 18/0/6 | 0.9262× (CR) |
| 3.13.18 | 1 | medium | rate | Python loop | 338.38150 | 53.58162 | 6.3153× | 6/0/0 | 5.4803× (D) |
| 3.13.18 | 2 | medium | rate | Python loop | 344.37729 | 55.84642 | 6.1665× | 6/0/0 | 5.4736× (V) |
| 3.13.18 | 1 | medium | rate | Python formula | 261.05254 | 53.58162 | 4.8721× | 6/0/0 | 4.2928× (G) |
| 3.13.18 | 2 | medium | rate | Python formula | 254.02771 | 55.84642 | 4.5487× | 6/0/0 | 3.9838× (V) |
| 3.13.18 | 1 | medium | rate | Python tailored | 243.19496 | 53.58162 | 4.5388× | 6/0/0 | 4.2975× (G) |
| 3.13.18 | 2 | medium | rate | Python tailored | 262.68404 | 55.84642 | 4.7037× | 6/0/0 | 3.8105× (V) |
| 3.13.18 | 1 | medium | rate | Go tailored | 55.89987 | 53.58162 | 1.0433× | 6/0/0 | 1.0040× (G) |
| 3.13.18 | 2 | medium | rate | Go tailored | 64.55254 | 55.84642 | 1.1559× | 5/0/1 | 0.9858× (G) |
| 3.13.18 | 1 | medium | rounded | Python loop | 384.10704 | 52.55238 | 7.3090× | 6/0/0 | 6.5604× (BD) |
| 3.13.18 | 2 | medium | rounded | Python loop | 393.02592 | 61.51833 | 6.3888× | 6/0/0 | 5.4414× (AY) |
| 3.13.18 | 1 | medium | rounded | Python formula | 242.91533 | 52.55238 | 4.6223× | 6/0/0 | 4.2159× (BD) |
| 3.13.18 | 2 | medium | rounded | Python formula | 276.52500 | 61.51833 | 4.4950× | 6/0/0 | 4.0294× (AY) |
| 3.13.18 | 1 | medium | rounded | Python tailored | 243.15842 | 52.55238 | 4.6270× | 6/0/0 | 4.2966× (BD) |
| 3.13.18 | 2 | medium | rounded | Python tailored | 251.65367 | 61.51833 | 4.0907× | 6/0/0 | 3.4067× (AS) |
| 3.13.18 | 1 | medium | rounded | Go tailored | 54.71942 | 52.55238 | 1.0412× | 3/0/3 | 0.9734× (BD) |
| 3.13.18 | 2 | medium | rounded | Go tailored | 63.72375 | 61.51833 | 1.0358× | 4/0/2 | 0.9660× (AY) |
| 3.13.18 | 1 | medium | paired | Python loop | 342.99025 | 56.64642 | 6.0549× | 6/0/0 | 5.4758× (BQ) |
| 3.13.18 | 2 | medium | paired | Python loop | 335.54767 | 53.12971 | 6.3156× | 6/0/0 | 5.5453× (BU) |
| 3.13.18 | 1 | medium | paired | Python formula | 262.21817 | 56.64642 | 4.6290× | 6/0/0 | 4.2291× (BO) |
| 3.13.18 | 2 | medium | paired | Python formula | 238.51191 | 53.12971 | 4.4892× | 6/0/0 | 3.3056× (BU) |
| 3.13.18 | 1 | medium | paired | Python tailored | 262.37467 | 56.64642 | 4.6318× | 6/0/0 | 4.3340× (BO) |
| 3.13.18 | 2 | medium | paired | Python tailored | 233.50771 | 53.12971 | 4.3950× | 6/0/0 | 3.1510× (BU) |
| 3.13.18 | 1 | medium | paired | Go tailored | 58.18583 | 56.64642 | 1.0272× | 4/0/2 | 0.9223× (BO) |
| 3.13.18 | 2 | medium | paired | Go tailored | 56.55721 | 53.12971 | 1.0645× | 6/0/0 | 1.0326× (BU) |
| 3.13.18 | 1 | medium | grid | Python loop | 449.86204 | 58.14546 | 7.7368× | 6/0/0 | 6.7023× (CR) |
| 3.13.18 | 2 | medium | grid | Python loop | 422.62050 | 55.33662 | 7.6373× | 6/0/0 | 5.9246× (CR) |
| 3.13.18 | 1 | medium | grid | Python formula | 263.28696 | 58.14546 | 4.5281× | 6/0/0 | 4.2966× (CI) |
| 3.13.18 | 2 | medium | grid | Python formula | 237.60117 | 55.33662 | 4.2937× | 6/0/0 | 3.8152× (CI) |
| 3.13.18 | 1 | medium | grid | Python tailored | 265.17267 | 58.14546 | 4.5605× | 6/0/0 | 4.2642× (CI) |
| 3.13.18 | 2 | medium | grid | Python tailored | 234.32600 | 55.33662 | 4.2346× | 6/0/0 | 3.8373× (CR) |
| 3.13.18 | 1 | medium | grid | Go tailored | 58.49483 | 58.14546 | 1.0060× | 4/0/2 | 0.9414× (CI) |
| 3.13.18 | 2 | medium | grid | Go tailored | 56.81054 | 55.33662 | 1.0266× | 3/0/3 | 0.9262× (CR) |
| 3.13.18 | 1 | large | All | Python loop | 4026.05271 | 274.22816 | 14.6814× | 24/0/0 | 8.0621× (D) |
| 3.13.18 | 2 | large | All | Python loop | 4153.03429 | 247.25270 | 16.7967× | 24/0/0 | 7.5543× (D) |
| 3.13.18 | 1 | large | All | Python formula | 1204.62688 | 274.22816 | 4.3928× | 24/0/0 | 2.7910× (AS) |
| 3.13.18 | 2 | large | All | Python formula | 1123.77779 | 247.25270 | 4.5451× | 24/0/0 | 3.2852× (AY) |
| 3.13.18 | 1 | large | All | Python tailored | 1177.36008 | 274.22816 | 4.2934× | 24/0/0 | 2.3679× (AS) |
| 3.13.18 | 2 | large | All | Python tailored | 1148.09508 | 247.25270 | 4.6434× | 24/0/0 | 2.8896× (G) |
| 3.13.18 | 1 | large | All | Go tailored | 287.65575 | 274.22816 | 1.0490× | 14/0/10 | 0.6110× (AS) |
| 3.13.18 | 2 | large | All | Go tailored | 273.37013 | 247.25270 | 1.1056× | 16/0/8 | 0.8563× (CJ) |
| 3.13.18 | 1 | large | rate | Python loop | 782.13617 | 59.13408 | 13.2265× | 6/0/0 | 8.0621× (D) |
| 3.13.18 | 2 | large | rate | Python loop | 787.21688 | 66.95937 | 11.7566× | 6/0/0 | 7.5543× (D) |
| 3.13.18 | 1 | large | rate | Python formula | 303.73446 | 59.13408 | 5.1364× | 6/0/0 | 4.3708× (G) |
| 3.13.18 | 2 | large | rate | Python formula | 297.08867 | 66.95937 | 4.4368× | 6/0/0 | 3.4937× (G) |
| 3.13.18 | 1 | large | rate | Python tailored | 287.19475 | 59.13408 | 4.8567× | 6/0/0 | 4.1977× (G) |
| 3.13.18 | 2 | large | rate | Python tailored | 279.15175 | 66.95937 | 4.1690× | 6/0/0 | 2.8896× (G) |
| 3.13.18 | 1 | large | rate | Go tailored | 69.53308 | 59.13408 | 1.1759× | 5/0/1 | 0.9474× (D) |
| 3.13.18 | 2 | large | rate | Go tailored | 69.38733 | 66.95937 | 1.0363× | 4/0/2 | 0.9042× (G) |
| 3.13.18 | 1 | large | rounded | Python loop | 1002.61983 | 79.02262 | 12.6878× | 6/0/0 | 9.8310× (AS) |
| 3.13.18 | 2 | large | rounded | Python loop | 1089.28283 | 64.54225 | 16.8771× | 6/0/0 | 12.9865× (AN) |
| 3.13.18 | 1 | large | rounded | Python formula | 298.37100 | 79.02262 | 3.7758× | 6/0/0 | 2.7910× (AS) |
| 3.13.18 | 2 | large | rounded | Python formula | 282.72250 | 64.54225 | 4.3804× | 6/0/0 | 3.2852× (AY) |
| 3.13.18 | 1 | large | rounded | Python tailored | 296.13596 | 79.02262 | 3.7475× | 6/0/0 | 2.3679× (AS) |
| 3.13.18 | 2 | large | rounded | Python tailored | 311.72708 | 64.54225 | 4.8298× | 6/0/0 | 3.9967× (AY) |
| 3.13.18 | 1 | large | rounded | Go tailored | 68.10763 | 79.02262 | 0.8619× | 1/0/5 | 0.6110× (AS) |
| 3.13.18 | 2 | large | rounded | Go tailored | 70.41121 | 64.54225 | 1.0909× | 4/0/2 | 0.8664× (AY) |
| 3.13.18 | 1 | large | paired | Python loop | 720.63333 | 66.63879 | 10.8140× | 6/0/0 | 9.0222× (BP) |
| 3.13.18 | 2 | large | paired | Python loop | 741.97792 | 54.84117 | 13.5296× | 6/0/0 | 11.3605× (BQ) |
| 3.13.18 | 1 | large | paired | Python formula | 295.68179 | 66.63879 | 4.4371× | 6/0/0 | 3.9134× (BU) |
| 3.13.18 | 2 | large | paired | Python formula | 258.82200 | 54.84117 | 4.7195× | 6/0/0 | 3.3734× (BJ) |
| 3.13.18 | 1 | large | paired | Python tailored | 290.58992 | 66.63879 | 4.3607× | 6/0/0 | 3.8640× (BU) |
| 3.13.18 | 2 | large | paired | Python tailored | 282.90629 | 54.84117 | 5.1586× | 6/0/0 | 4.4017× (BJ) |
| 3.13.18 | 1 | large | paired | Go tailored | 69.10400 | 66.63879 | 1.0370× | 4/0/2 | 0.9468× (BU) |
| 3.13.18 | 2 | large | paired | Go tailored | 65.14025 | 54.84117 | 1.1878× | 4/0/2 | 0.9577× (BT) |
| 3.13.18 | 1 | large | grid | Python loop | 1520.66338 | 69.43267 | 21.9013× | 6/0/0 | 16.2149× (CR) |
| 3.13.18 | 2 | large | grid | Python loop | 1534.55667 | 60.90992 | 25.1939× | 6/0/0 | 15.1364× (CR) |
| 3.13.18 | 1 | large | grid | Python formula | 306.83963 | 69.43267 | 4.4192× | 6/0/0 | 4.1192× (BW) |
| 3.13.18 | 2 | large | grid | Python formula | 285.14463 | 60.90992 | 4.6814× | 6/0/0 | 4.1370× (BW) |
| 3.13.18 | 1 | large | grid | Python tailored | 303.43946 | 69.43267 | 4.3703× | 6/0/0 | 3.9914× (CJ) |
| 3.13.18 | 2 | large | grid | Python tailored | 274.30996 | 60.90992 | 4.5035× | 6/0/0 | 3.9639× (CR) |
| 3.13.18 | 1 | large | grid | Go tailored | 80.91104 | 69.43267 | 1.1653× | 4/0/2 | 0.9678× (BY) |
| 3.13.18 | 2 | large | grid | Go tailored | 68.43133 | 60.90992 | 1.1235× | 4/0/2 | 0.8563× (CJ) |
| 3.15.3 | 1 | small | All | Python loop | 931.28650 | 224.09733 | 4.1557× | 24/0/0 | 3.1888× (D) |
| 3.15.3 | 2 | small | All | Python loop | 911.58787 | 228.37900 | 3.9916× | 24/0/0 | 2.8056× (AY) |
| 3.15.3 | 1 | small | All | Python formula | 939.87946 | 224.09733 | 4.1941× | 24/0/0 | 3.2281× (BJ) |
| 3.15.3 | 2 | small | All | Python formula | 925.55575 | 228.37900 | 4.0527× | 24/0/0 | 3.0210× (BJ) |
| 3.15.3 | 1 | small | All | Python tailored | 952.40046 | 224.09733 | 4.2499× | 24/0/0 | 3.1775× (BJ) |
| 3.15.3 | 2 | small | All | Python tailored | 952.84912 | 228.37900 | 4.1722× | 24/0/0 | 3.3857× (AE) |
| 3.15.3 | 1 | small | All | Go tailored | 243.88971 | 224.09733 | 1.0883× | 18/0/6 | 0.8624× (BO) |
| 3.15.3 | 2 | small | All | Go tailored | 230.86104 | 228.37900 | 1.0109× | 14/0/10 | 0.6396× (AE) |
| 3.15.3 | 1 | small | rate | Python loop | 234.38800 | 55.02483 | 4.2597× | 6/0/0 | 3.1888× (D) |
| 3.15.3 | 2 | small | rate | Python loop | 232.44208 | 57.42721 | 4.0476× | 6/0/0 | 3.6443× (AE) |
| 3.15.3 | 1 | small | rate | Python formula | 242.50513 | 55.02483 | 4.4072× | 6/0/0 | 3.7727× (D) |
| 3.15.3 | 2 | small | rate | Python formula | 243.18563 | 57.42721 | 4.2347× | 6/0/0 | 3.6004× (AE) |
| 3.15.3 | 1 | small | rate | Python tailored | 226.47408 | 55.02483 | 4.1159× | 6/0/0 | 3.2178× (D) |
| 3.15.3 | 2 | small | rate | Python tailored | 225.63362 | 57.42721 | 3.9290× | 6/0/0 | 3.3857× (AE) |
| 3.15.3 | 1 | small | rate | Go tailored | 58.87879 | 55.02483 | 1.0700× | 4/0/2 | 0.8935× (D) |
| 3.15.3 | 2 | small | rate | Go tailored | 56.50200 | 57.42721 | 0.9839× | 3/0/3 | 0.6396× (AE) |
| 3.15.3 | 1 | small | rounded | Python loop | 237.10454 | 56.39467 | 4.2044× | 6/0/0 | 3.8759× (AN) |
| 3.15.3 | 2 | small | rounded | Python loop | 229.88708 | 60.67383 | 3.7889× | 6/0/0 | 2.8056× (AY) |
| 3.15.3 | 1 | small | rounded | Python formula | 226.98058 | 56.39467 | 4.0249× | 6/0/0 | 3.4433× (BD) |
| 3.15.3 | 2 | small | rounded | Python formula | 224.52850 | 60.67383 | 3.7006× | 6/0/0 | 3.3510× (BD) |
| 3.15.3 | 1 | small | rounded | Python tailored | 246.57608 | 56.39467 | 4.3723× | 6/0/0 | 3.7778× (AM) |
| 3.15.3 | 2 | small | rounded | Python tailored | 253.09438 | 60.67383 | 4.1714× | 6/0/0 | 3.8612× (AS) |
| 3.15.3 | 1 | small | rounded | Go tailored | 63.94729 | 56.39467 | 1.1339× | 5/0/1 | 0.9382× (AM) |
| 3.15.3 | 2 | small | rounded | Go tailored | 60.06733 | 60.67383 | 0.9900× | 4/0/2 | 0.8145× (BD) |
| 3.15.3 | 1 | small | paired | Python loop | 219.13458 | 57.40117 | 3.8176× | 6/0/0 | 3.3269× (BJ) |
| 3.15.3 | 2 | small | paired | Python loop | 225.14433 | 55.72500 | 4.0403× | 6/0/0 | 3.0434× (BJ) |
| 3.15.3 | 1 | small | paired | Python formula | 233.06754 | 57.40117 | 4.0603× | 6/0/0 | 3.2281× (BJ) |
| 3.15.3 | 2 | small | paired | Python formula | 233.36479 | 55.72500 | 4.1878× | 6/0/0 | 3.0210× (BJ) |
| 3.15.3 | 1 | small | paired | Python tailored | 224.94217 | 57.40117 | 3.9188× | 6/0/0 | 3.1775× (BJ) |
| 3.15.3 | 2 | small | paired | Python tailored | 237.85979 | 55.72500 | 4.2685× | 6/0/0 | 3.5945× (BJ) |
| 3.15.3 | 1 | small | paired | Go tailored | 57.84979 | 57.40117 | 1.0078× | 4/0/2 | 0.8624× (BO) |
| 3.15.3 | 2 | small | paired | Go tailored | 60.29600 | 55.72500 | 1.0820× | 4/0/2 | 0.7770× (BJ) |
| 3.15.3 | 1 | small | grid | Python loop | 240.65938 | 55.27667 | 4.3537× | 6/0/0 | 3.5811× (CI) |
| 3.15.3 | 2 | small | grid | Python loop | 224.11437 | 54.55296 | 4.1082× | 6/0/0 | 3.7242× (CI) |
| 3.15.3 | 1 | small | grid | Python formula | 237.32621 | 55.27667 | 4.2934× | 6/0/0 | 3.7517× (CI) |
| 3.15.3 | 2 | small | grid | Python formula | 224.47683 | 54.55296 | 4.1148× | 6/0/0 | 3.7772× (CJ) |
| 3.15.3 | 1 | small | grid | Python tailored | 254.40813 | 55.27667 | 4.6025× | 6/0/0 | 4.1867× (BW) |
| 3.15.3 | 2 | small | grid | Python tailored | 236.26133 | 54.55296 | 4.3309× | 6/0/0 | 3.7182× (CJ) |
| 3.15.3 | 1 | small | grid | Go tailored | 63.21383 | 55.27667 | 1.1436× | 5/0/1 | 0.9942× (CR) |
| 3.15.3 | 2 | small | grid | Go tailored | 53.99571 | 54.55296 | 0.9898× | 3/0/3 | 0.8931× (CJ) |
| 3.15.3 | 1 | medium | All | Python loop | 1399.84600 | 222.24304 | 6.2987× | 24/0/0 | 4.2423× (BP) |
| 3.15.3 | 2 | medium | All | Python loop | 1390.27313 | 235.52917 | 5.9028× | 24/0/0 | 3.8990× (D) |
| 3.15.3 | 1 | medium | All | Python formula | 980.56688 | 222.24304 | 4.4121× | 24/0/0 | 3.4544× (BH) |
| 3.15.3 | 2 | medium | All | Python formula | 1006.22075 | 235.52917 | 4.2722× | 24/0/0 | 3.2867× (BP) |
| 3.15.3 | 1 | medium | All | Python tailored | 969.11988 | 222.24304 | 4.3606× | 24/0/0 | 3.3051× (G) |
| 3.15.3 | 2 | medium | All | Python tailored | 980.83042 | 235.52917 | 4.1644× | 24/0/0 | 3.2822× (D) |
| 3.15.3 | 1 | medium | All | Go tailored | 239.56321 | 222.24304 | 1.0779× | 15/0/9 | 0.8118× (R) |
| 3.15.3 | 2 | medium | All | Go tailored | 246.45709 | 235.52917 | 1.0464× | 16/0/8 | 0.6988× (CI) |
| 3.15.3 | 1 | medium | rate | Python loop | 337.16521 | 61.21608 | 5.5078× | 6/0/0 | 4.8848× (D) |
| 3.15.3 | 2 | medium | rate | Python loop | 335.88217 | 58.23037 | 5.7682× | 6/0/0 | 3.8990× (D) |
| 3.15.3 | 1 | medium | rate | Python formula | 244.71217 | 61.21608 | 3.9975× | 6/0/0 | 3.5278× (V) |
| 3.15.3 | 2 | medium | rate | Python formula | 275.49250 | 58.23037 | 4.7311× | 6/0/0 | 3.6899× (G) |
| 3.15.3 | 1 | medium | rate | Python tailored | 235.58079 | 61.21608 | 3.8483× | 6/0/0 | 3.3051× (G) |
| 3.15.3 | 2 | medium | rate | Python tailored | 255.84813 | 58.23037 | 4.3937× | 6/0/0 | 3.2822× (D) |
| 3.15.3 | 1 | medium | rate | Go tailored | 58.02654 | 61.21608 | 0.9479× | 1/0/5 | 0.8118× (R) |
| 3.15.3 | 2 | medium | rate | Go tailored | 65.74496 | 58.23037 | 1.1290× | 5/0/1 | 0.9147× (G) |
| 3.15.3 | 1 | medium | rounded | Python loop | 363.17025 | 54.12271 | 6.7101× | 6/0/0 | 5.4151× (BH) |
| 3.15.3 | 2 | medium | rounded | Python loop | 369.69179 | 57.41262 | 6.4392× | 6/0/0 | 5.2016× (BD) |
| 3.15.3 | 1 | medium | rounded | Python formula | 231.80517 | 54.12271 | 4.2830× | 6/0/0 | 3.4544× (BH) |
| 3.15.3 | 2 | medium | rounded | Python formula | 248.50534 | 57.41262 | 4.3284× | 6/0/0 | 4.0259× (AY) |
| 3.15.3 | 1 | medium | rounded | Python tailored | 234.29629 | 54.12271 | 4.3290× | 6/0/0 | 3.7687× (BH) |
| 3.15.3 | 2 | medium | rounded | Python tailored | 242.83725 | 57.41262 | 4.2297× | 6/0/0 | 3.6707× (BD) |
| 3.15.3 | 1 | medium | rounded | Go tailored | 56.60600 | 54.12271 | 1.0459× | 4/0/2 | 0.8609× (BH) |
| 3.15.3 | 2 | medium | rounded | Go tailored | 61.91388 | 57.41262 | 1.0784× | 4/0/2 | 0.7464× (BD) |
| 3.15.3 | 1 | medium | paired | Python loop | 311.27475 | 55.50529 | 5.6080× | 6/0/0 | 4.2423× (BP) |
| 3.15.3 | 2 | medium | paired | Python loop | 317.53246 | 60.76996 | 5.2252× | 6/0/0 | 3.9387× (BP) |
| 3.15.3 | 1 | medium | paired | Python formula | 256.63138 | 55.50529 | 4.6235× | 6/0/0 | 4.4749× (BQ) |
| 3.15.3 | 2 | medium | paired | Python formula | 244.39296 | 60.76996 | 4.0216× | 6/0/0 | 3.2867× (BP) |
| 3.15.3 | 1 | medium | paired | Python tailored | 257.89679 | 55.50529 | 4.6463× | 6/0/0 | 3.8121× (BQ) |
| 3.15.3 | 2 | medium | paired | Python tailored | 240.39188 | 60.76996 | 3.9558× | 6/0/0 | 3.5026× (BP) |
| 3.15.3 | 1 | medium | paired | Go tailored | 63.13329 | 55.50529 | 1.1374× | 5/0/1 | 0.8873× (BQ) |
| 3.15.3 | 2 | medium | paired | Go tailored | 62.87396 | 60.76996 | 1.0346× | 4/0/2 | 0.8026× (BO) |
| 3.15.3 | 1 | medium | grid | Python loop | 388.23579 | 51.39896 | 7.5534× | 6/0/0 | 5.9374× (CO) |
| 3.15.3 | 2 | medium | grid | Python loop | 367.16671 | 59.11621 | 6.2109× | 6/0/0 | 4.9555× (CR) |
| 3.15.3 | 1 | medium | grid | Python formula | 247.41817 | 51.39896 | 4.8137× | 6/0/0 | 4.1196× (CO) |
| 3.15.3 | 2 | medium | grid | Python formula | 237.82996 | 59.11621 | 4.0231× | 6/0/0 | 3.2968× (CI) |
| 3.15.3 | 1 | medium | grid | Python tailored | 241.34600 | 51.39896 | 4.6955× | 6/0/0 | 4.3123× (CO) |
| 3.15.3 | 2 | medium | grid | Python tailored | 241.75317 | 59.11621 | 4.0895× | 6/0/0 | 3.5460× (CI) |
| 3.15.3 | 1 | medium | grid | Go tailored | 61.79738 | 51.39896 | 1.2023× | 5/0/1 | 0.9474× (CO) |
| 3.15.3 | 2 | medium | grid | Go tailored | 55.92429 | 59.11621 | 0.9460× | 3/0/3 | 0.6988× (CI) |
| 3.15.3 | 1 | large | All | Python loop | 3583.19437 | 301.53392 | 11.8832× | 24/0/0 | 3.0885× (BD) |
| 3.15.3 | 2 | large | All | Python loop | 3528.17746 | 267.22175 | 13.2032× | 24/0/0 | 5.3503× (BP) |
| 3.15.3 | 1 | large | All | Python formula | 1042.75962 | 301.53392 | 3.4582× | 23/0/1 | 0.8047× (BD) |
| 3.15.3 | 2 | large | All | Python formula | 1051.31246 | 267.22175 | 3.9342× | 24/0/0 | 2.9239× (BH) |
| 3.15.3 | 1 | large | All | Python tailored | 1054.16100 | 301.53392 | 3.4960× | 23/0/1 | 0.8860× (BD) |
| 3.15.3 | 2 | large | All | Python tailored | 1027.97029 | 267.22175 | 3.8469× | 24/0/0 | 3.1610× (BP) |
| 3.15.3 | 1 | large | All | Go tailored | 278.24379 | 301.53392 | 0.9228× | 16/0/8 | 0.2241× (BD) |
| 3.15.3 | 2 | large | All | Go tailored | 275.94508 | 267.22175 | 1.0326× | 18/0/6 | 0.8108× (BP) |
| 3.15.3 | 1 | large | rate | Python loop | 760.09296 | 64.59067 | 11.7678× | 6/0/0 | 6.5834× (D) |
| 3.15.3 | 2 | large | rate | Python loop | 773.74854 | 70.40908 | 10.9893× | 6/0/0 | 5.9851× (D) |
| 3.15.3 | 1 | large | rate | Python formula | 260.73971 | 64.59067 | 4.0368× | 6/0/0 | 3.3803× (AE) |
| 3.15.3 | 2 | large | rate | Python formula | 275.28375 | 70.40908 | 3.9098× | 6/0/0 | 3.4499× (R) |
| 3.15.3 | 1 | large | rate | Python tailored | 264.98763 | 64.59067 | 4.1026× | 6/0/0 | 3.5959× (D) |
| 3.15.3 | 2 | large | rate | Python tailored | 274.63362 | 70.40908 | 3.9005× | 6/0/0 | 3.6487× (D) |
| 3.15.3 | 1 | large | rate | Go tailored | 67.30504 | 64.59067 | 1.0420× | 5/0/1 | 0.8417× (V) |
| 3.15.3 | 2 | large | rate | Go tailored | 74.96792 | 70.40908 | 1.0647× | 6/0/0 | 1.0172× (R) |
| 3.15.3 | 1 | large | rounded | Python loop | 947.38762 | 110.09313 | 8.6053× | 6/0/0 | 3.0885× (BD) |
| 3.15.3 | 2 | large | rounded | Python loop | 945.17242 | 63.54733 | 14.8735× | 6/0/0 | 12.6519× (AM) |
| 3.15.3 | 1 | large | rounded | Python formula | 256.85821 | 110.09313 | 2.3331× | 5/0/1 | 0.8047× (BD) |
| 3.15.3 | 2 | large | rounded | Python formula | 246.70700 | 63.54733 | 3.8823× | 6/0/0 | 2.9239× (BH) |
| 3.15.3 | 1 | large | rounded | Python tailored | 272.04458 | 110.09313 | 2.4710× | 5/0/1 | 0.8860× (BD) |
| 3.15.3 | 2 | large | rounded | Python tailored | 246.53721 | 63.54733 | 3.8796× | 6/0/0 | 3.1782× (AM) |
| 3.15.3 | 1 | large | rounded | Go tailored | 73.51562 | 110.09313 | 0.6678× | 4/0/2 | 0.2241× (BD) |
| 3.15.3 | 2 | large | rounded | Go tailored | 67.76508 | 63.54733 | 1.0664× | 5/0/1 | 0.9819× (AS) |
| 3.15.3 | 1 | large | paired | Python loop | 605.23021 | 62.95942 | 9.6130× | 6/0/0 | 5.6071× (BQ) |
| 3.15.3 | 2 | large | paired | Python loop | 602.16450 | 60.85646 | 9.8948× | 6/0/0 | 5.3503× (BP) |
| 3.15.3 | 1 | large | paired | Python formula | 263.97038 | 62.95942 | 4.1927× | 6/0/0 | 3.3258× (BU) |
| 3.15.3 | 2 | large | paired | Python formula | 251.07008 | 60.85646 | 4.1256× | 6/0/0 | 2.9278× (BT) |
| 3.15.3 | 1 | large | paired | Python tailored | 249.96312 | 62.95942 | 3.9702× | 6/0/0 | 3.4393× (BQ) |
| 3.15.3 | 2 | large | paired | Python tailored | 235.33588 | 60.85646 | 3.8671× | 6/0/0 | 3.1610× (BP) |
| 3.15.3 | 1 | large | paired | Go tailored | 65.20383 | 62.95942 | 1.0356× | 3/0/3 | 0.6929× (BO) |
| 3.15.3 | 2 | large | paired | Go tailored | 60.94571 | 60.85646 | 1.0015× | 3/0/3 | 0.8108× (BP) |
| 3.15.3 | 1 | large | grid | Python loop | 1270.48358 | 63.89071 | 19.8853× | 6/0/0 | 13.0296× (CR) |
| 3.15.3 | 2 | large | grid | Python loop | 1207.09200 | 72.40887 | 16.6705× | 6/0/0 | 12.1927× (CR) |
| 3.15.3 | 1 | large | grid | Python formula | 261.19133 | 63.89071 | 4.0881× | 6/0/0 | 3.0170× (CO) |
| 3.15.3 | 2 | large | grid | Python formula | 278.25163 | 72.40887 | 3.8428× | 6/0/0 | 3.6994× (CO) |
| 3.15.3 | 1 | large | grid | Python tailored | 267.16567 | 63.89071 | 4.1816× | 6/0/0 | 3.8130× (CO) |
| 3.15.3 | 2 | large | grid | Python tailored | 271.46358 | 72.40887 | 3.7490× | 6/0/0 | 3.5867× (CO) |
| 3.15.3 | 1 | large | grid | Go tailored | 72.21929 | 63.89071 | 1.1304× | 4/0/2 | 0.7997× (CO) |
| 3.15.3 | 2 | large | grid | Go tailored | 72.26638 | 72.40887 | 0.9980× | 4/0/2 | 0.8593× (CI) |

## With inputs in memory

| Python | Pass | Size | Family | Control | Control ms | Packet ms | Ratio | W/T/L | Minimum |
| --- | ---: | --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| 3.13.18 | 1 | small | All | Python loop | 0.05896 | 0.14095 | 0.4183× | 3/0/21 | 0.1006× (BO) |
| 3.13.18 | 2 | small | All | Python loop | 0.05513 | 0.11238 | 0.4906× | 2/0/22 | 0.1920× (CI) |
| 3.13.18 | 1 | small | All | Python formula | 1.76467 | 0.14095 | 12.5194× | 24/0/0 | 3.3987× (BO) |
| 3.13.18 | 2 | small | All | Python formula | 1.34850 | 0.11238 | 12.0000× | 24/0/0 | 4.4042× (CI) |
| 3.13.18 | 1 | small | All | Python tailored | 0.06213 | 0.14095 | 0.4408× | 2/0/22 | 0.1005× (BJ) |
| 3.13.18 | 2 | small | All | Python tailored | 0.06266 | 0.11238 | 0.5576× | 4/0/20 | 0.1785× (BQ) |
| 3.13.18 | 1 | small | All | Go tailored | 0.01029 | 0.14095 | 0.0730× | 0/0/24 | 0.0174× (BJ) |
| 3.13.18 | 2 | small | All | Go tailored | 0.00829 | 0.11238 | 0.0738× | 0/0/24 | 0.0311× (R) |
| 3.13.18 | 1 | small | rate | Python loop | 0.01333 | 0.02733 | 0.4879× | 1/0/5 | 0.3583× (AA) |
| 3.13.18 | 2 | small | rate | Python loop | 0.01263 | 0.02296 | 0.5500× | 0/0/6 | 0.2966× (AE) |
| 3.13.18 | 1 | small | rate | Python formula | 0.40217 | 0.02733 | 14.7136× | 6/0/0 | 9.6644× (G) |
| 3.13.18 | 2 | small | rate | Python formula | 0.30854 | 0.02296 | 13.4399× | 6/0/0 | 6.8527× (R) |
| 3.13.18 | 1 | small | rate | Python tailored | 0.01000 | 0.02733 | 0.3659× | 0/0/6 | 0.2499× (G) |
| 3.13.18 | 2 | small | rate | Python tailored | 0.00858 | 0.02296 | 0.3739× | 0/0/6 | 0.1862× (AE) |
| 3.13.18 | 1 | small | rate | Go tailored | 0.00217 | 0.02733 | 0.0793× | 0/0/6 | 0.0467× (AA) |
| 3.13.18 | 2 | small | rate | Go tailored | 0.00137 | 0.02296 | 0.0599× | 0/0/6 | 0.0311× (R) |
| 3.13.18 | 1 | small | rounded | Python loop | 0.01179 | 0.01641 | 0.7184× | 2/0/4 | 0.2667× (BD) |
| 3.13.18 | 2 | small | rounded | Python loop | 0.01300 | 0.02092 | 0.6215× | 1/0/5 | 0.3571× (AY) |
| 3.13.18 | 1 | small | rounded | Python formula | 0.36083 | 0.01641 | 21.9819× | 6/0/0 | 11.6444× (BD) |
| 3.13.18 | 2 | small | rounded | Python formula | 0.33071 | 0.02092 | 15.8105× | 6/0/0 | 8.1881× (BD) |
| 3.13.18 | 1 | small | rounded | Python tailored | 0.01004 | 0.01641 | 0.6118× | 0/0/6 | 0.3248× (AN) |
| 3.13.18 | 2 | small | rounded | Python tailored | 0.01954 | 0.02092 | 0.9343× | 2/0/4 | 0.2699× (AY) |
| 3.13.18 | 1 | small | rounded | Go tailored | 0.00263 | 0.01641 | 0.1599× | 0/0/6 | 0.0667× (BD) |
| 3.13.18 | 2 | small | rounded | Go tailored | 0.00217 | 0.02092 | 0.1036× | 0/0/6 | 0.0513× (BD) |
| 3.13.18 | 1 | small | paired | Python loop | 0.01092 | 0.05558 | 0.1964× | 0/0/6 | 0.1006× (BO) |
| 3.13.18 | 2 | small | paired | Python loop | 0.01221 | 0.02800 | 0.4360× | 0/0/6 | 0.3350× (BT) |
| 3.13.18 | 1 | small | paired | Python formula | 0.36696 | 0.05558 | 6.6021× | 6/0/0 | 3.3987× (BO) |
| 3.13.18 | 2 | small | paired | Python formula | 0.35387 | 0.02800 | 12.6379× | 6/0/0 | 7.9232× (BJ) |
| 3.13.18 | 1 | small | paired | Python tailored | 0.01083 | 0.05558 | 0.1949× | 1/0/5 | 0.1005× (BJ) |
| 3.13.18 | 2 | small | paired | Python tailored | 0.01141 | 0.02800 | 0.4077× | 0/0/6 | 0.1785× (BQ) |
| 3.13.18 | 1 | small | paired | Go tailored | 0.00183 | 0.05558 | 0.0329× | 0/0/6 | 0.0174× (BJ) |
| 3.13.18 | 2 | small | paired | Go tailored | 0.00229 | 0.02800 | 0.0819× | 0/0/6 | 0.0643× (BQ) |
| 3.13.18 | 1 | small | grid | Python loop | 0.02292 | 0.04162 | 0.5505× | 0/0/6 | 0.3255× (CJ) |
| 3.13.18 | 2 | small | grid | Python loop | 0.01729 | 0.04050 | 0.4270× | 1/0/5 | 0.1920× (CI) |
| 3.13.18 | 1 | small | grid | Python formula | 0.63471 | 0.04162 | 15.2486× | 6/0/0 | 5.8886× (CJ) |
| 3.13.18 | 2 | small | grid | Python formula | 0.35537 | 0.04050 | 8.7747× | 6/0/0 | 4.4042× (CI) |
| 3.13.18 | 1 | small | grid | Python tailored | 0.03125 | 0.04162 | 0.7508× | 1/0/5 | 0.3443× (CJ) |
| 3.13.18 | 2 | small | grid | Python tailored | 0.02312 | 0.04050 | 0.5710× | 2/0/4 | 0.3123× (CI) |
| 3.13.18 | 1 | small | grid | Go tailored | 0.00366 | 0.04162 | 0.0881× | 0/0/6 | 0.0325× (CJ) |
| 3.13.18 | 2 | small | grid | Go tailored | 0.00246 | 0.04050 | 0.0607× | 0/0/6 | 0.0372× (CI) |
| 3.13.18 | 1 | medium | All | Python loop | 560.08146 | 0.29250 | 1914.7888× | 24/0/0 | 555.9960× (BT) |
| 3.13.18 | 2 | medium | All | Python loop | 590.21271 | 0.35613 | 1657.3143× | 24/0/0 | 618.3180× (BP) |
| 3.13.18 | 1 | medium | All | Python formula | 1.79421 | 0.29250 | 6.1340× | 24/0/0 | 2.9304× (BT) |
| 3.13.18 | 2 | medium | All | Python formula | 2.27862 | 0.35613 | 6.3984× | 24/0/0 | 3.6769× (BT) |
| 3.13.18 | 1 | medium | All | Python tailored | 0.11954 | 0.29250 | 0.4087× | 2/0/22 | 0.0697× (BJ) |
| 3.13.18 | 2 | medium | All | Python tailored | 0.14275 | 0.35613 | 0.4008× | 1/0/23 | 0.0842× (BQ) |
| 3.13.18 | 1 | medium | All | Go tailored | 0.01600 | 0.29250 | 0.0547× | 0/0/24 | 0.0105× (BP) |
| 3.13.18 | 2 | medium | All | Go tailored | 0.01746 | 0.35613 | 0.0490× | 0/0/24 | 0.0209× (BT) |
| 3.13.18 | 1 | medium | rate | Python loop | 128.78483 | 0.03413 | 3773.6934× | 6/0/0 | 1608.4734× (D) |
| 3.13.18 | 2 | medium | rate | Python loop | 104.12362 | 0.03358 | 3100.3938× | 6/0/0 | 2080.6010× (R) |
| 3.13.18 | 1 | medium | rate | Python formula | 0.41800 | 0.03413 | 12.2483× | 6/0/0 | 6.5143× (V) |
| 3.13.18 | 2 | medium | rate | Python formula | 0.44900 | 0.03358 | 13.3695× | 6/0/0 | 7.6449× (R) |
| 3.13.18 | 1 | medium | rate | Python tailored | 0.01900 | 0.03413 | 0.5568× | 1/0/5 | 0.2256× (AE) |
| 3.13.18 | 2 | medium | rate | Python tailored | 0.01488 | 0.03358 | 0.4430× | 0/0/6 | 0.2459× (R) |
| 3.13.18 | 1 | medium | rate | Go tailored | 0.00383 | 0.03413 | 0.1123× | 0/0/6 | 0.0475× (V) |
| 3.13.18 | 2 | medium | rate | Go tailored | 0.00325 | 0.03358 | 0.0968× | 0/0/6 | 0.0438× (R) |
| 3.13.18 | 1 | medium | rounded | Python loop | 134.34325 | 0.03175 | 4231.5500× | 6/0/0 | 2493.5871× (AM) |
| 3.13.18 | 2 | medium | rounded | Python loop | 134.70271 | 0.02842 | 4740.0488× | 6/0/0 | 2734.0251× (AN) |
| 3.13.18 | 1 | medium | rounded | Python formula | 0.27808 | 0.03175 | 8.7591× | 6/0/0 | 3.7712× (AM) |
| 3.13.18 | 2 | medium | rounded | Python formula | 0.32762 | 0.02842 | 11.5287× | 6/0/0 | 5.4213× (AN) |
| 3.13.18 | 1 | medium | rounded | Python tailored | 0.01654 | 0.03175 | 0.5210× | 1/0/5 | 0.2211× (AS) |
| 3.13.18 | 2 | medium | rounded | Python tailored | 0.01758 | 0.02842 | 0.6187× | 1/0/5 | 0.2326× (AN) |
| 3.13.18 | 1 | medium | rounded | Go tailored | 0.00333 | 0.03175 | 0.1050× | 0/0/6 | 0.0149× (AM) |
| 3.13.18 | 2 | medium | rounded | Go tailored | 0.00363 | 0.02842 | 0.1276× | 0/0/6 | 0.0818× (AN) |
| 3.13.18 | 1 | medium | paired | Python loop | 96.52275 | 0.11446 | 843.2880× | 6/0/0 | 555.9960× (BT) |
| 3.13.18 | 2 | medium | paired | Python loop | 110.52550 | 0.11683 | 946.0127× | 6/0/0 | 618.3180× (BP) |
| 3.13.18 | 1 | medium | paired | Python formula | 0.41821 | 0.11446 | 3.6537× | 6/0/0 | 2.9304× (BT) |
| 3.13.18 | 2 | medium | paired | Python formula | 0.53754 | 0.11683 | 4.6009× | 6/0/0 | 3.6769× (BT) |
| 3.13.18 | 1 | medium | paired | Python tailored | 0.01679 | 0.11446 | 0.1467× | 0/0/6 | 0.0697× (BJ) |
| 3.13.18 | 2 | medium | paired | Python tailored | 0.02904 | 0.11683 | 0.2486× | 0/0/6 | 0.0842× (BQ) |
| 3.13.18 | 1 | medium | paired | Go tailored | 0.00279 | 0.11446 | 0.0244× | 0/0/6 | 0.0105× (BP) |
| 3.13.18 | 2 | medium | paired | Go tailored | 0.00371 | 0.11683 | 0.0317× | 0/0/6 | 0.0209× (BT) |
| 3.13.18 | 1 | medium | grid | Python loop | 200.43062 | 0.11217 | 1786.8788× | 6/0/0 | 1234.0377× (CJ) |
| 3.13.18 | 2 | medium | grid | Python loop | 240.86087 | 0.17729 | 1358.5623× | 6/0/0 | 730.7689× (CR) |
| 3.13.18 | 1 | medium | grid | Python formula | 0.67992 | 0.11217 | 6.0616× | 6/0/0 | 5.1583× (BW) |
| 3.13.18 | 2 | medium | grid | Python formula | 0.96446 | 0.17729 | 5.4400× | 6/0/0 | 4.5215× (CR) |
| 3.13.18 | 1 | medium | grid | Python tailored | 0.06721 | 0.11217 | 0.5992× | 0/0/6 | 0.4549× (CJ) |
| 3.13.18 | 2 | medium | grid | Python tailored | 0.08125 | 0.17729 | 0.4583× | 0/0/6 | 0.2535× (BY) |
| 3.13.18 | 1 | medium | grid | Go tailored | 0.00604 | 0.11217 | 0.0539× | 0/0/6 | 0.0256× (CI) |
| 3.13.18 | 2 | medium | grid | Go tailored | 0.00688 | 0.17729 | 0.0388× | 0/0/6 | 0.0278× (BY) |
| 3.13.18 | 1 | large | All | Python loop | 3444.12979 | 0.32650 | 10548.5395× | 24/0/0 | 2816.3044× (CR) |
| 3.13.18 | 2 | large | All | Python loop | 3306.35887 | 0.43946 | 7523.7027× | 24/0/0 | 1451.2326× (V) |
| 3.13.18 | 1 | large | All | Python formula | 2.25092 | 0.32650 | 6.8940× | 24/0/0 | 3.2007× (CR) |
| 3.13.18 | 2 | large | All | Python formula | 2.77500 | 0.43946 | 6.3146× | 24/0/0 | 1.2508× (V) |
| 3.13.18 | 1 | large | All | Python tailored | 0.14967 | 0.32650 | 0.4584× | 3/0/21 | 0.0731× (BT) |
| 3.13.18 | 2 | large | All | Python tailored | 0.17545 | 0.43946 | 0.3993× | 3/0/21 | 0.0530× (V) |
| 3.13.18 | 1 | large | All | Go tailored | 0.03212 | 0.32650 | 0.0984× | 0/0/24 | 0.0151× (CR) |
| 3.13.18 | 2 | large | All | Go tailored | 0.02208 | 0.43946 | 0.0502× | 0/0/24 | 0.0090× (V) |
| 3.13.18 | 1 | large | rate | Python loop | 687.06296 | 0.03867 | 17768.7164× | 6/0/0 | 4798.3269× (D) |
| 3.13.18 | 2 | large | rate | Python loop | 584.94208 | 0.11983 | 4881.2290× | 6/0/0 | 1451.2326× (V) |
| 3.13.18 | 1 | large | rate | Python formula | 0.54150 | 0.03867 | 14.0042× | 6/0/0 | 7.8253× (D) |
| 3.13.18 | 2 | large | rate | Python formula | 0.60954 | 0.11983 | 5.0865× | 6/0/0 | 1.2508× (V) |
| 3.13.18 | 1 | large | rate | Python tailored | 0.02279 | 0.03867 | 0.5894× | 1/0/5 | 0.1050× (D) |
| 3.13.18 | 2 | large | rate | Python tailored | 0.01679 | 0.11983 | 0.1401× | 0/0/6 | 0.0530× (V) |
| 3.13.18 | 1 | large | rate | Go tailored | 0.00467 | 0.03867 | 0.1207× | 0/0/6 | 0.0876× (AE) |
| 3.13.18 | 2 | large | rate | Go tailored | 0.00467 | 0.11983 | 0.0389× | 0/0/6 | 0.0090× (V) |
| 3.13.18 | 1 | large | rounded | Python loop | 1007.57046 | 0.03483 | 28924.9141× | 6/0/0 | 19888.8139× (AY) |
| 3.13.18 | 2 | large | rounded | Python loop | 721.63092 | 0.02888 | 24991.5469× | 6/0/0 | 22013.8739× (BD) |
| 3.13.18 | 1 | large | rounded | Python formula | 0.39104 | 0.03483 | 11.2259× | 6/0/0 | 6.5892× (AY) |
| 3.13.18 | 2 | large | rounded | Python formula | 0.44417 | 0.02888 | 15.3824× | 6/0/0 | 11.6037× (BD) |
| 3.13.18 | 1 | large | rounded | Python tailored | 0.02454 | 0.03483 | 0.7045× | 2/0/4 | 0.4105× (AY) |
| 3.13.18 | 2 | large | rounded | Python tailored | 0.02446 | 0.02888 | 0.8470× | 2/0/4 | 0.4954× (BH) |
| 3.13.18 | 1 | large | rounded | Go tailored | 0.00467 | 0.03483 | 0.1340× | 0/0/6 | 0.0789× (AM) |
| 3.13.18 | 2 | large | rounded | Go tailored | 0.00442 | 0.02888 | 0.1530× | 0/0/6 | 0.1081× (BD) |
| 3.13.18 | 1 | large | paired | Python loop | 448.89225 | 0.10025 | 4477.6835× | 6/0/0 | 2818.6956× (BT) |
| 3.13.18 | 2 | large | paired | Python loop | 503.63421 | 0.11154 | 4515.2384× | 6/0/0 | 2208.4411× (BP) |
| 3.13.18 | 1 | large | paired | Python formula | 0.42408 | 0.10025 | 4.2302× | 6/0/0 | 3.3496× (BU) |
| 3.13.18 | 2 | large | paired | Python formula | 0.55763 | 0.11154 | 4.9993× | 6/0/0 | 3.4105× (BP) |
| 3.13.18 | 1 | large | paired | Python tailored | 0.01742 | 0.10025 | 0.1737× | 0/0/6 | 0.0731× (BT) |
| 3.13.18 | 2 | large | paired | Python tailored | 0.03192 | 0.11154 | 0.2861× | 0/0/6 | 0.0711× (BP) |
| 3.13.18 | 1 | large | paired | Go tailored | 0.00421 | 0.10025 | 0.0420× | 0/0/6 | 0.0243× (BQ) |
| 3.13.18 | 2 | large | paired | Go tailored | 0.00404 | 0.11154 | 0.0362× | 0/0/6 | 0.0271× (BU) |
| 3.13.18 | 1 | large | grid | Python loop | 1300.60413 | 0.15275 | 8514.5375× | 6/0/0 | 2816.3044× (CR) |
| 3.13.18 | 2 | large | grid | Python loop | 1496.15167 | 0.17921 | 8348.6879× | 6/0/0 | 5372.6409× (CR) |
| 3.13.18 | 1 | large | grid | Python formula | 0.89429 | 0.15275 | 5.8546× | 6/0/0 | 3.2007× (CR) |
| 3.13.18 | 2 | large | grid | Python formula | 1.16367 | 0.17921 | 6.4934× | 6/0/0 | 4.0340× (BW) |
| 3.13.18 | 1 | large | grid | Python tailored | 0.08492 | 0.15275 | 0.5559× | 0/0/6 | 0.3500× (BY) |
| 3.13.18 | 2 | large | grid | Python tailored | 0.10229 | 0.17921 | 0.5708× | 1/0/5 | 0.2846× (BY) |
| 3.13.18 | 1 | large | grid | Go tailored | 0.01858 | 0.15275 | 0.1216× | 0/0/6 | 0.0151× (CR) |
| 3.13.18 | 2 | large | grid | Go tailored | 0.00896 | 0.17921 | 0.0500× | 0/0/6 | 0.0238× (BY) |
| 3.15.3 | 1 | small | All | Python loop | 0.05079 | 0.09917 | 0.5122× | 4/0/20 | 0.2000× (CJ) |
| 3.15.3 | 2 | small | All | Python loop | 0.05692 | 0.09320 | 0.6107× | 4/0/20 | 0.3087× (AE) |
| 3.15.3 | 1 | small | All | Python formula | 1.18308 | 0.09917 | 11.9303× | 24/0/0 | 6.5573× (BH) |
| 3.15.3 | 2 | small | All | Python formula | 1.04596 | 0.09320 | 11.2221× | 24/0/0 | 7.1933× (CI) |
| 3.15.3 | 1 | small | All | Python tailored | 0.04654 | 0.09917 | 0.4693× | 2/0/22 | 0.1329× (BQ) |
| 3.15.3 | 2 | small | All | Python tailored | 0.05300 | 0.09320 | 0.5686× | 2/0/22 | 0.1357× (AE) |
| 3.15.3 | 1 | small | All | Go tailored | 0.00904 | 0.09917 | 0.0912× | 0/0/24 | 0.0469× (AA) |
| 3.15.3 | 2 | small | All | Go tailored | 0.00713 | 0.09320 | 0.0765× | 0/0/24 | 0.0337× (BT) |
| 3.15.3 | 1 | small | rate | Python loop | 0.00954 | 0.02162 | 0.4413× | 0/0/6 | 0.2675× (V) |
| 3.15.3 | 2 | small | rate | Python loop | 0.01596 | 0.02058 | 0.7753× | 1/0/5 | 0.3087× (AE) |
| 3.15.3 | 1 | small | rate | Python formula | 0.25312 | 0.02162 | 11.7057× | 6/0/0 | 8.8095× (AE) |
| 3.15.3 | 2 | small | rate | Python formula | 0.24175 | 0.02058 | 11.7452× | 6/0/0 | 7.9430× (R) |
| 3.15.3 | 1 | small | rate | Python tailored | 0.00708 | 0.02162 | 0.3275× | 0/0/6 | 0.2221× (AE) |
| 3.15.3 | 2 | small | rate | Python tailored | 0.00704 | 0.02058 | 0.3421× | 0/0/6 | 0.1357× (AE) |
| 3.15.3 | 1 | small | rate | Go tailored | 0.00179 | 0.02162 | 0.0829× | 0/0/6 | 0.0469× (AA) |
| 3.15.3 | 2 | small | rate | Go tailored | 0.00192 | 0.02058 | 0.0931× | 0/0/6 | 0.0488× (AA) |
| 3.15.3 | 1 | small | rounded | Python loop | 0.01633 | 0.01638 | 0.9974× | 4/0/2 | 0.6047× (AS) |
| 3.15.3 | 2 | small | rounded | Python loop | 0.01171 | 0.01204 | 0.9724× | 3/0/3 | 0.6617× (BH) |
| 3.15.3 | 1 | small | rounded | Python formula | 0.26342 | 0.01638 | 16.0865× | 6/0/0 | 6.5573× (BH) |
| 3.15.3 | 2 | small | rounded | Python formula | 0.19525 | 0.01204 | 16.2169× | 6/0/0 | 10.4384× (BD) |
| 3.15.3 | 1 | small | rounded | Python tailored | 0.01050 | 0.01638 | 0.6412× | 1/0/5 | 0.3308× (BH) |
| 3.15.3 | 2 | small | rounded | Python tailored | 0.00712 | 0.01204 | 0.5917× | 0/0/6 | 0.3999× (BH) |
| 3.15.3 | 1 | small | rounded | Go tailored | 0.00233 | 0.01638 | 0.1425× | 0/0/6 | 0.0646× (AY) |
| 3.15.3 | 2 | small | rounded | Go tailored | 0.00146 | 0.01204 | 0.1210× | 0/0/6 | 0.0866× (BD) |
| 3.15.3 | 1 | small | paired | Python loop | 0.01042 | 0.02800 | 0.3720× | 0/0/6 | 0.2175× (BO) |
| 3.15.3 | 2 | small | paired | Python loop | 0.01196 | 0.02567 | 0.4659× | 0/0/6 | 0.3333× (BO) |
| 3.15.3 | 1 | small | paired | Python formula | 0.28337 | 0.02800 | 10.1205× | 6/0/0 | 6.6027× (BJ) |
| 3.15.3 | 2 | small | paired | Python formula | 0.25883 | 0.02567 | 10.0847× | 6/0/0 | 7.8937× (BU) |
| 3.15.3 | 1 | small | paired | Python tailored | 0.00883 | 0.02800 | 0.3154× | 0/0/6 | 0.1329× (BQ) |
| 3.15.3 | 2 | small | paired | Python tailored | 0.01137 | 0.02567 | 0.4432× | 0/0/6 | 0.2448× (BJ) |
| 3.15.3 | 1 | small | paired | Go tailored | 0.00188 | 0.02800 | 0.0670× | 0/0/6 | 0.0497× (BJ) |
| 3.15.3 | 2 | small | paired | Go tailored | 0.00154 | 0.02567 | 0.0601× | 0/0/6 | 0.0337× (BT) |
| 3.15.3 | 1 | small | grid | Python loop | 0.01450 | 0.03317 | 0.4372× | 0/0/6 | 0.2000× (CJ) |
| 3.15.3 | 2 | small | grid | Python loop | 0.01729 | 0.03492 | 0.4953× | 0/0/6 | 0.3382× (CI) |
| 3.15.3 | 1 | small | grid | Python formula | 0.38317 | 0.03317 | 11.5527× | 6/0/0 | 7.2851× (CO) |
| 3.15.3 | 2 | small | grid | Python formula | 0.35012 | 0.03492 | 10.0276× | 6/0/0 | 7.1933× (CI) |
| 3.15.3 | 1 | small | grid | Python tailored | 0.02013 | 0.03317 | 0.6068× | 1/0/5 | 0.3304× (CJ) |
| 3.15.3 | 2 | small | grid | Python tailored | 0.02746 | 0.03492 | 0.7864× | 2/0/4 | 0.5080× (BY) |
| 3.15.3 | 1 | small | grid | Go tailored | 0.00304 | 0.03317 | 0.0917× | 0/0/6 | 0.0577× (BW) |
| 3.15.3 | 2 | small | grid | Go tailored | 0.00221 | 0.03492 | 0.0633× | 0/0/6 | 0.0435× (CI) |
| 3.15.3 | 1 | medium | All | Python loop | 493.50496 | 0.29842 | 1653.7372× | 24/0/0 | 357.9996× (BQ) |
| 3.15.3 | 2 | medium | All | Python loop | 435.49038 | 0.26800 | 1624.9459× | 24/0/0 | 354.4264× (BQ) |
| 3.15.3 | 1 | medium | All | Python formula | 1.82854 | 0.29842 | 6.1275× | 24/0/0 | 3.5770× (BO) |
| 3.15.3 | 2 | medium | All | Python formula | 1.45354 | 0.26800 | 5.4236× | 24/0/0 | 2.4703× (BQ) |
| 3.15.3 | 1 | medium | All | Python tailored | 0.12417 | 0.29842 | 0.4161× | 0/0/24 | 0.0666× (D) |
| 3.15.3 | 2 | medium | All | Python tailored | 0.10133 | 0.26800 | 0.3781× | 2/0/22 | 0.0775× (BQ) |
| 3.15.3 | 1 | medium | All | Go tailored | 0.01387 | 0.29842 | 0.0465× | 0/0/24 | 0.0125× (D) |
| 3.15.3 | 2 | medium | All | Go tailored | 0.01179 | 0.26800 | 0.0440× | 0/0/24 | 0.0170× (BT) |
| 3.15.3 | 1 | medium | rate | Python loop | 105.36112 | 0.03796 | 2775.5828× | 6/0/0 | 679.9583× (D) |
| 3.15.3 | 2 | medium | rate | Python loop | 99.61725 | 0.03242 | 3072.9941× | 6/0/0 | 1309.4348× (R) |
| 3.15.3 | 1 | medium | rate | Python formula | 0.38221 | 0.03796 | 10.0687× | 6/0/0 | 4.1334× (D) |
| 3.15.3 | 2 | medium | rate | Python formula | 0.29379 | 0.03242 | 9.0629× | 6/0/0 | 4.3478× (R) |
| 3.15.3 | 1 | medium | rate | Python tailored | 0.01775 | 0.03796 | 0.4676× | 0/0/6 | 0.0666× (D) |
| 3.15.3 | 2 | medium | rate | Python tailored | 0.00917 | 0.03242 | 0.2828× | 0/0/6 | 0.1087× (R) |
| 3.15.3 | 1 | medium | rate | Go tailored | 0.00304 | 0.03796 | 0.0801× | 0/0/6 | 0.0125× (D) |
| 3.15.3 | 2 | medium | rate | Go tailored | 0.00246 | 0.03242 | 0.0758× | 0/0/6 | 0.0337× (G) |
| 3.15.3 | 1 | medium | rounded | Python loop | 140.33763 | 0.03142 | 4466.9327× | 6/0/0 | 2321.2421× (AM) |
| 3.15.3 | 2 | medium | rounded | Python loop | 132.48821 | 0.03296 | 4019.6665× | 6/0/0 | 2073.0381× (BH) |
| 3.15.3 | 1 | medium | rounded | Python formula | 0.30325 | 0.03142 | 9.6524× | 6/0/0 | 7.5518× (AM) |
| 3.15.3 | 2 | medium | rounded | Python formula | 0.24600 | 0.03296 | 7.4636× | 6/0/0 | 4.3642× (BH) |
| 3.15.3 | 1 | medium | rounded | Python tailored | 0.01433 | 0.03142 | 0.4562× | 0/0/6 | 0.3599× (AM) |
| 3.15.3 | 2 | medium | rounded | Python tailored | 0.01504 | 0.03296 | 0.4563× | 1/0/5 | 0.2834× (BH) |
| 3.15.3 | 1 | medium | rounded | Go tailored | 0.00271 | 0.03142 | 0.0862× | 0/0/6 | 0.0460× (AM) |
| 3.15.3 | 2 | medium | rounded | Go tailored | 0.00271 | 0.03296 | 0.0821× | 0/0/6 | 0.0231× (AY) |
| 3.15.3 | 1 | medium | paired | Python loop | 85.11079 | 0.12821 | 663.8493× | 6/0/0 | 357.9996× (BQ) |
| 3.15.3 | 2 | medium | paired | Python loop | 70.54646 | 0.08217 | 858.5637× | 6/0/0 | 354.4264× (BQ) |
| 3.15.3 | 1 | medium | paired | Python formula | 0.49717 | 0.12821 | 3.8778× | 6/0/0 | 3.5770× (BO) |
| 3.15.3 | 2 | medium | paired | Python formula | 0.29787 | 0.08217 | 3.6252× | 6/0/0 | 2.4703× (BQ) |
| 3.15.3 | 1 | medium | paired | Python tailored | 0.03046 | 0.12821 | 0.2376× | 0/0/6 | 0.1048× (BT) |
| 3.15.3 | 2 | medium | paired | Python tailored | 0.01400 | 0.08217 | 0.1704× | 0/0/6 | 0.0775× (BQ) |
| 3.15.3 | 1 | medium | paired | Go tailored | 0.00400 | 0.12821 | 0.0312× | 0/0/6 | 0.0174× (BJ) |
| 3.15.3 | 2 | medium | paired | Go tailored | 0.00237 | 0.08217 | 0.0289× | 0/0/6 | 0.0170× (BT) |
| 3.15.3 | 1 | medium | grid | Python loop | 162.69542 | 0.10083 | 1613.5136× | 6/0/0 | 577.0751× (CR) |
| 3.15.3 | 2 | medium | grid | Python loop | 132.83846 | 0.12046 | 1102.7782× | 6/0/0 | 942.1353× (CR) |
| 3.15.3 | 1 | medium | grid | Python formula | 0.64592 | 0.10083 | 6.4058× | 6/0/0 | 3.9474× (CR) |
| 3.15.3 | 2 | medium | grid | Python formula | 0.61587 | 0.12046 | 5.1128× | 6/0/0 | 3.2406× (BY) |
| 3.15.3 | 1 | medium | grid | Python tailored | 0.06162 | 0.10083 | 0.6112× | 0/0/6 | 0.3774× (BY) |
| 3.15.3 | 2 | medium | grid | Python tailored | 0.06313 | 0.12046 | 0.5240× | 1/0/5 | 0.2442× (BY) |
| 3.15.3 | 1 | medium | grid | Go tailored | 0.00413 | 0.10083 | 0.0409× | 0/0/6 | 0.0255× (CR) |
| 3.15.3 | 2 | medium | grid | Go tailored | 0.00425 | 0.12046 | 0.0353× | 0/0/6 | 0.0234× (CI) |
| 3.15.3 | 1 | large | All | Python loop | 2745.57646 | 0.30888 | 8888.8702× | 24/0/0 | 1674.7156× (BQ) |
| 3.15.3 | 2 | large | All | Python loop | 2451.44142 | 0.31333 | 7823.8324× | 24/0/0 | 1307.2611× (BQ) |
| 3.15.3 | 1 | large | All | Python formula | 2.09213 | 0.30888 | 6.7733× | 24/0/0 | 3.7479× (BT) |
| 3.15.3 | 2 | large | All | Python formula | 1.62117 | 0.31333 | 5.1740× | 24/0/0 | 2.6041× (BU) |
| 3.15.3 | 1 | large | All | Python tailored | 0.14225 | 0.30888 | 0.4605× | 3/0/21 | 0.0807× (BT) |
| 3.15.3 | 2 | large | All | Python tailored | 0.11613 | 0.31333 | 0.3706× | 0/0/24 | 0.0611× (BQ) |
| 3.15.3 | 1 | large | All | Go tailored | 0.01845 | 0.30888 | 0.0597× | 0/0/24 | 0.0193× (CR) |
| 3.15.3 | 2 | large | All | Go tailored | 0.01587 | 0.31333 | 0.0507× | 0/0/24 | 0.0185× (BQ) |
| 3.15.3 | 1 | large | rate | Python loop | 548.35725 | 0.03754 | 14605.7226× | 6/0/0 | 9732.1775× (AE) |
| 3.15.3 | 2 | large | rate | Python loop | 507.14075 | 0.04754 | 10667.8885× | 6/0/0 | 3093.3977× (D) |
| 3.15.3 | 1 | large | rate | Python formula | 0.42821 | 0.03754 | 11.4055× | 6/0/0 | 7.4102× (AA) |
| 3.15.3 | 2 | large | rate | Python formula | 0.32400 | 0.04754 | 6.8155× | 6/0/0 | 2.7443× (R) |
| 3.15.3 | 1 | large | rate | Python tailored | 0.02013 | 0.03754 | 0.5361× | 1/0/5 | 0.2133× (AE) |
| 3.15.3 | 2 | large | rate | Python tailored | 0.01204 | 0.04754 | 0.2533× | 0/0/6 | 0.0795× (D) |
| 3.15.3 | 1 | large | rate | Go tailored | 0.00366 | 0.03754 | 0.0976× | 0/0/6 | 0.0512× (AA) |
| 3.15.3 | 2 | large | rate | Go tailored | 0.00354 | 0.04754 | 0.0745× | 0/0/6 | 0.0324× (R) |
| 3.15.3 | 1 | large | rounded | Python loop | 837.74417 | 0.03291 | 25451.7444× | 6/0/0 | 15632.7035× (AN) |
| 3.15.3 | 2 | large | rounded | Python loop | 672.64104 | 0.02654 | 25342.5153× | 6/0/0 | 19210.3058× (AN) |
| 3.15.3 | 1 | large | rounded | Python formula | 0.37271 | 0.03291 | 11.3234× | 6/0/0 | 9.0273× (BH) |
| 3.15.3 | 2 | large | rounded | Python formula | 0.27488 | 0.02654 | 10.3563× | 6/0/0 | 7.6309× (BD) |
| 3.15.3 | 1 | large | rounded | Python tailored | 0.03000 | 0.03291 | 0.9114× | 2/0/4 | 0.4745× (AY) |
| 3.15.3 | 2 | large | rounded | Python tailored | 0.01954 | 0.02654 | 0.7363× | 0/0/6 | 0.5053× (BH) |
| 3.15.3 | 1 | large | rounded | Go tailored | 0.00450 | 0.03291 | 0.1367× | 0/0/6 | 0.0994× (BH) |
| 3.15.3 | 2 | large | rounded | Go tailored | 0.00462 | 0.02654 | 0.1742× | 0/0/6 | 0.0886× (AY) |
| 3.15.3 | 1 | large | paired | Python loop | 392.50471 | 0.10679 | 3675.3786× | 6/0/0 | 1674.7156× (BQ) |
| 3.15.3 | 2 | large | paired | Python loop | 363.34725 | 0.10958 | 3315.7264× | 6/0/0 | 1307.2611× (BQ) |
| 3.15.3 | 1 | large | paired | Python formula | 0.47746 | 0.10679 | 4.4709× | 6/0/0 | 3.7479× (BT) |
| 3.15.3 | 2 | large | paired | Python formula | 0.39346 | 0.10958 | 3.5905× | 6/0/0 | 2.6041× (BU) |
| 3.15.3 | 1 | large | paired | Python tailored | 0.01829 | 0.10679 | 0.1713× | 0/0/6 | 0.0807× (BT) |
| 3.15.3 | 2 | large | paired | Python tailored | 0.01550 | 0.10958 | 0.1414× | 0/0/6 | 0.0611× (BQ) |
| 3.15.3 | 1 | large | paired | Go tailored | 0.00475 | 0.10679 | 0.0445× | 0/0/6 | 0.0229× (BU) |
| 3.15.3 | 2 | large | paired | Go tailored | 0.00312 | 0.10958 | 0.0285× | 0/0/6 | 0.0185× (BQ) |
| 3.15.3 | 1 | large | grid | Python loop | 966.97033 | 0.13163 | 7346.3475× | 6/0/0 | 2776.5897× (CR) |
| 3.15.3 | 2 | large | grid | Python loop | 908.31238 | 0.12967 | 7005.0158× | 6/0/0 | 4620.3080× (CR) |
| 3.15.3 | 1 | large | grid | Python formula | 0.81375 | 0.13163 | 6.1823× | 6/0/0 | 4.2409× (BY) |
| 3.15.3 | 2 | large | grid | Python formula | 0.62883 | 0.12967 | 4.8496× | 6/0/0 | 3.5843× (BY) |
| 3.15.3 | 1 | large | grid | Python tailored | 0.07383 | 0.13163 | 0.5609× | 0/0/6 | 0.3640× (CR) |
| 3.15.3 | 2 | large | grid | Python tailored | 0.06904 | 0.12967 | 0.5325× | 0/0/6 | 0.2313× (BY) |
| 3.15.3 | 1 | large | grid | Go tailored | 0.00554 | 0.13163 | 0.0421× | 0/0/6 | 0.0193× (CR) |
| 3.15.3 | 2 | large | grid | Go tailored | 0.00458 | 0.12967 | 0.0353× | 0/0/6 | 0.0255× (BY) |
