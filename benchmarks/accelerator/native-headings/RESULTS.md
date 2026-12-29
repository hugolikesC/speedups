# First import and batch indexing with a built extension

**Native met the first-use criterion against both controls on both builds.**

The primary comparison uses 2,003 previously seen repository pages. First charges the selected module import through the complete ordered answer. Both Python controls have valid bytecode caches. The extension is already built. These measurements cannot establish an installation gain or transfer to unseen repositories.

## Primary decision on Transfer in First

| CPython | Control | Paired median | Ratio range | Native W/T/L |
| --- | --- | --- | --- | --- |
| 3.13.18 | Reference | 4.10442 | 3.95941–4.41658 | 6/0/0 |
| 3.13.18 | DL | 2.87869 | 2.84231–2.92449 | 6/0/0 |
| 3.15.3 | Reference | 4.11868 | 3.90666–11.49893 | 6/0/0 |
| 3.15.3 | DL | 2.62551 | 2.31911–2.69127 | 6/0/0 |

Each ratio divides the control time by Native time in the same round. Above one favors Native. A win requires all four medians strictly above one before rounding. Ranges and wins, ties and losses use the six matched rounds. A dash marks an unavailable comparison.

## One-off builds

| CPython | Build subprocess ns |
| --- | --- |
| 3.13.18 | 259840209 |
| 3.15.3 | 241532542 |

Each duration covers a single local invocation of the extension builder. The build, preparation of Python files, interpreter startup, data loading and answer validation are outside both batch intervals.

## Inputs

| Panel | Pages | Bytes | Headings | Empty indexes |
| --- | --- | --- | --- | --- |
| Transfer | 2,003 | 10,231,623 | 7,584 | 2 |
| Stress | 15 | 984,331 | 23,079 | 1 |
| Corners | 95 | 6,653 | 186 | 13 |
| DA | 1 | 65,596 | 2 | 0 |
| DF | 1 | 65,664 | 2 | 0 |
| DM | 1 | 65,717 | 11,980 | 0 |

Stress contains fifteen deliberately constructed strings. DA, DF and DM are singleton repeats from Stress. Corners contains short correctness examples. Prepared times one complete batch with the selected module ready and no warmup call. Each observation has a fresh process on one arm64 Mac. System caches may persist.

## All results

Durations are median nanoseconds with minimum and maximum in parentheses. The Transfer rows in First repeat the primary data. See the [plan](PLAN.md) and [reproduction instructions](README.md).

### First on CPython 3.13.18

| Panel | Control | Control ns | Native ns | Paired median | Ratio range | Native W/T/L |
| --- | --- | --- | --- | --- | --- | --- |
| Transfer | Reference | 17007708 (16631667–18272333) | 4123104 (4098333–4249917) | 4.10442 | 3.95941–4.41658 | 6/0/0 |
| Transfer | DL | 11906729 (11799875–12099000) | 4123104 (4098333–4249917) | 2.87869 | 2.84231–2.92449 | 6/0/0 |
| Stress | Reference | 18249083 (18066833–18315708) | 2459416.5 (2342500–2577625) | 7.42007 | 7.10565–7.71263 | 6/0/0 |
| Stress | DL | 30374958 (29940958–30461625) | 2459416.5 (2342500–2577625) | 12.35839 | 11.61572–12.82595 | 6/0/0 |
| Corners | Reference | 4785229 (4605458–5183166) | 377020.5 (342750–398292) | 12.60489 | 12.11078–13.89589 | 6/0/0 |
| Corners | DL | 371520.5 (358917–392667) | 377020.5 (342750–398292) | 0.97266 | 0.90275–1.14564 | 2/0/4 |
| DA | Reference | 4604187.5 (4422958–4747458) | 365542 (357166–421792) | 12.52604 | 10.48611–12.98226 | 6/0/0 |
| DA | DL | 1547083.5 (1490541–1594041) | 365542 (357166–421792) | 4.17933 | 3.60229–4.35484 | 6/0/0 |
| DF | Reference | 4889854 (4724167–5164542) | 379375.5 (360708–1110750) | 12.89620 | 4.64960–13.75073 | 6/0/0 |
| DF | DL | 193542 (185334–235291) | 379375.5 (360708–1110750) | 0.49702 | 0.18752–0.65230 | 0/0/6 |
| DM | Reference | 7638354.5 (7273208–9999291) | 1075459 (1037708–1157750) | 7.08076 | 6.90659–8.63683 | 6/0/0 |
| DM | DL | 5653520.5 (5535791–10520375) | 1075459 (1037708–1157750) | 5.33017 | 4.97362–9.19747 | 6/0/0 |

### First on CPython 3.15.3

| Panel | Control | Control ns | Native ns | Paired median | Ratio range | Native W/T/L |
| --- | --- | --- | --- | --- | --- | --- |
| Transfer | Reference | 16919187.5 (16376791–50861667) | 4172500 (4094792–4704042) | 4.11868 | 3.90666–11.49893 | 6/0/0 |
| Transfer | DL | 10920645.5 (10841000–11092083) | 4172500 (4094792–4704042) | 2.62551 | 2.31911–2.69127 | 6/0/0 |
| Stress | Reference | 18614375.5 (18447708–18815459) | 2239792 (2128958–2380417) | 8.29929 | 7.81141–8.83787 | 6/0/0 |
| Stress | DL | 22604458 (22331167–22701125) | 2239792 (2128958–2380417) | 10.04211 | 9.45659–10.59599 | 6/0/0 |
| Corners | Reference | 4365375 (4151125–4450459) | 425375 (411583–492958) | 10.16226 | 8.90855–10.35185 | 6/0/0 |
| Corners | DL | 321354 (315666–350500) | 425375 (411583–492958) | 0.75907 | 0.71101–0.78086 | 0/0/6 |
| DA | Reference | 4306104.5 (4206250–7792208) | 405479.5 (384666–452084) | 11.01022 | 10.20006–17.23620 | 6/0/0 |
| DA | DL | 1216750.5 (1171334–1242708) | 405479.5 (384666–452084) | 3.00095 | 2.64359–3.23062 | 6/0/0 |
| DF | Reference | 4541062.5 (4486583–5091333) | 447833 (425292–500541) | 10.13736 | 8.96347–11.97138 | 6/0/0 |
| DF | DL | 198312 (182167–242084) | 447833 (425292–500541) | 0.45115 | 0.42111–0.48364 | 0/0/6 |
| DM | Reference | 7158729.5 (7106625–7940667) | 963083 (929292–1307125) | 7.44334 | 6.07491–7.70401 | 6/0/0 |
| DM | DL | 3957291.5 (3824458–4105583) | 963083 (929292–1307125) | 4.00852 | 3.01383–4.34641 | 6/0/0 |

### Prepared on CPython 3.13.18

| Panel | Control | Control ns | Native ns | Paired median | Ratio range | Native W/T/L |
| --- | --- | --- | --- | --- | --- | --- |
| Transfer | Reference | 12119979 (11974375–12248500) | 3755125 (3623417–4184292) | 3.20035 | 2.92726–3.35909 | 6/0/0 |
| Transfer | DL | 11643520.5 (11580167–12189042) | 3755125 (3623417–4184292) | 3.09756 | 2.77717–3.28527 | 6/0/0 |
| Stress | Reference | 13595000 (13426458–14589750) | 2101312.5 (2025417–2252916) | 6.53470 | 5.98964–6.62898 | 6/0/0 |
| Stress | DL | 30173354 (29910458–31856167) | 2101312.5 (2025417–2252916) | 14.40362 | 13.27633–14.90399 | 6/0/0 |
| Corners | Reference | 158062.5 (152000–162042) | 30104 (27625–30625) | 5.30073 | 5.16381–5.50226 | 6/0/0 |
| Corners | DL | 227541.5 (208250–243083) | 30104 (27625–30625) | 7.56362 | 6.80000–8.34620 | 6/0/0 |
| DA | Reference | 98937.5 (93208–110500) | 10208.5 (9875–10667) | 9.43407 | 9.20482–11.09661 | 6/0/0 |
| DA | DL | 1391208.5 (1363375–1458541) | 10208.5 (9875–10667) | 137.58252 | 130.53553–143.27848 | 6/0/0 |
| DF | Reference | 417020.5 (392333–477583) | 44104 (43166–48167) | 9.34166 | 9.08894–10.22439 | 6/0/0 |
| DF | DL | 50583.5 (49458–58459) | 44104 (43166–48167) | 1.14962 | 1.02680–1.35428 | 6/0/0 |
| DM | Reference | 2788917 (2730542–3078417) | 730437.5 (701000–748042) | 3.90807 | 3.69226–4.11530 | 6/0/0 |
| DM | DL | 5392583 (5296333–5718416) | 730437.5 (701000–748042) | 7.48040 | 7.20202–8.02641 | 6/0/0 |

### Prepared on CPython 3.15.3

| Panel | Control | Control ns | Native ns | Paired median | Ratio range | Native W/T/L |
| --- | --- | --- | --- | --- | --- | --- |
| Transfer | Reference | 12139667 (12015375–12691375) | 3667125.5 (3581250–3875500) | 3.33545 | 3.24875–3.38904 | 6/0/0 |
| Transfer | DL | 10872500.5 (10625708–11390625) | 3667125.5 (3581250–3875500) | 2.98757 | 2.83198–3.10495 | 6/0/0 |
| Stress | Reference | 14182521 (14133292–15275750) | 1772146 (1718000–1824209) | 8.00648 | 7.77129–8.65952 | 6/0/0 |
| Stress | DL | 22399916.5 (22336958–22647125) | 1772146 (1718000–1824209) | 12.71117 | 12.27639–13.00172 | 6/0/0 |
| Corners | Reference | 162187.5 (156667–190875) | 30270.5 (30000–31458) | 5.24765 | 5.09276–6.36250 | 6/0/0 |
| Corners | DL | 190396 (184750–206084) | 30270.5 (30000–31458) | 6.19209 | 6.01068–6.77551 | 6/0/0 |
| DA | Reference | 99978.5 (97291–119792) | 10292 (10000–10541) | 9.73240 | 9.50251–11.78243 | 6/0/0 |
| DA | DL | 1076770.5 (1039458–1178125) | 10292 (10000–10541) | 106.09183 | 98.61095–114.93902 | 6/0/0 |
| DF | Reference | 451500 (431292–480416) | 44000 (42958–49166) | 10.13513 | 9.42889–10.99149 | 6/0/0 |
| DF | DL | 55834 (53959–58583) | 44000 (42958–49166) | 1.24846 | 1.16188–1.36240 | 6/0/0 |
| DM | Reference | 2821000 (2794833–3225708) | 577333.5 (546750–692750) | 5.07427 | 4.35619–5.35461 | 6/0/0 |
| DM | DL | 3745250 (3687959–3894416) | 577333.5 (546750–692750) | 6.55387 | 5.46187–6.78883 | 6/0/0 |

## Qualification and failures

All three arms passed the 2,348-page qualification on both builds. Native also matched the page-by-page API.

All 432 timed batches produced the complete expected answer.
