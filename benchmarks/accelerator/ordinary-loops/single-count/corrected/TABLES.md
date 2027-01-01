# Recognising loops with one count

For each pass sum the per-program medians. Ratios divide this sum for a control by the same sum for the trial. Values above one favour the trial. An interval spans all four passes. A gain requires a ratio above 1.10 on every pass. One ratio below 1/1.10 triggers a loss flag. Comparisons use the integer totals before rounding.

The two required small-input comparisons **passed**. The cost limit across panels **passed**. See the [precommitted rule](PLAN.md). These decisions apply only to comparisons with 0.43.

Saved counts calls that would have reached the planner and now call the original function sooner. Selected is the fixed [31-program launch subset](SUBSET.md). The All panel includes three groups from the earlier short-span comparison, with the endpoint programs counted once at each origin.

| Boundary | Panel | Size | Cases | Saved | Direct / trial | vs direct | 0.43 / trial | vs 0.43 |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | --- |
| Imported | Development | 8 | 192 | 22–25 | 0.0210–0.0272× | Loss flag | 1.8239–2.0414× | Gain |
| Imported | Development | 4,096 | 192 | 0–0 | 1.3042–1.5711× | Gain | 0.9952–0.9981× | Mixed or small |
| Imported | Additional | 8 | 120 | 26–27 | 0.0084–0.0116× | Loss flag | 1.5445–1.5970× | Gain |
| Imported | Additional | 4,096 | 120 | 0–0 | 2.5228–3.5461× | Gain | 0.9929–0.9992× | Mixed or small |
| Imported | Other shapes | 8 | 72 | 0–0 | 0.0065–0.0075× | Loss flag | 0.9856–1.0007× | Mixed or small |
| Imported | Other shapes | 4,096 | 72 | 0–0 | 1.2315–1.3074× | Gain | 0.9929–0.9978× | Mixed or small |
| Imported | All | 8 | 384 | 48–52 | 0.0103–0.0134× | Loss flag | 1.3977–1.4898× | Gain |
| Imported | All | 4,096 | 384 | 0–0 | 1.7505–2.2551× | Gain | 0.9955–0.9982× | Mixed or small |
| Empty | Selected | 8 | 31 | 21–23 | 0.9024–0.9250× | Loss flag | 1.0173–1.0369× | Mixed or small |
| Empty | Selected | 4,096 | 31 | 0–0 | 0.8554–0.8732× | Loss flag | 0.9916–0.9978× | Mixed or small |
| Prepared | Selected | 8 | 31 | 21–23 | 0.9369–0.9619× | Mixed or small | 1.0196–1.0425× | Mixed or small |
| Prepared | Selected | 4,096 | 31 | 0–0 | 0.9183–0.9294× | Mixed or small | 0.9816–1.0103× | Mixed or small |

## Timings in microseconds

Times are the mean per-program medians. Reads counts 0.43's calls to the planner. Shortcuts counts arithmetic replacements on both readers. Each comparison gives faster, tied and slower counts for the trial, followed by the lowest individual control/trial ratio.

| Boundary | Panel | Size | Python | Pass | Reads | Saved | Shortcuts | Direct µs | 0.43 µs | Trial µs | Direct / trial | vs direct | Worst | 0.43 / trial | vs 0.43 | Worst |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | --- | --- |
| Imported | Development | 8 | 3.13.18 | 1 | 46 | 24 | 0 | 0.799 | 60.054 | 30.705 | 0.0260× | 0/0/192 | 0.0029× (Expressions BU) | 1.9558× | 62/45/85 | 0.8807× (Field CI) |
| Imported | Development | 8 | 3.13.18 | 2 | 46 | 25 | 0 | 0.801 | 60.112 | 29.447 | 0.0272× | 0/0/192 | 0.0031× (Combined CI) | 2.0414× | 75/59/58 | 0.9562× (More combinations BY) |
| Imported | Development | 8 | 3.15.3 | 1 | 47 | 22 | 0 | 0.758 | 65.778 | 36.063 | 0.0210× | 0/0/192 | 0.0011× (Field CO) | 1.8239× | 73/62/57 | 0.8717× (Combined CO) |
| Imported | Development | 8 | 3.15.3 | 2 | 48 | 24 | 0 | 0.759 | 66.037 | 34.691 | 0.0219× | 0/0/192 | 0.0013× (Field CO) | 1.9036× | 95/54/43 | 0.7895× (More combinations BW) |
| Imported | Development | 4,096 | 3.13.18 | 1 | 141 | 0 | 133 | 428.724 | 272.291 | 272.889 | 1.5711× | 84/1/107 | 0.0014× (Field CO) | 0.9978× | 66/6/120 | 0.9336× (Varied BQ) |
| Imported | Development | 4,096 | 3.13.18 | 2 | 141 | 0 | 133 | 419.352 | 271.479 | 272.243 | 1.5404× | 85/0/107 | 0.0014× (Field CO) | 0.9972× | 76/7/109 | 0.9140× (Transfer BO) |
| Imported | Development | 4,096 | 3.15.3 | 1 | 141 | 0 | 133 | 371.888 | 283.790 | 285.156 | 1.3042× | 56/0/136 | 0.0011× (Field CO) | 0.9952× | 66/9/117 | 0.8641× (Transfer AE) |
| Imported | Development | 4,096 | 3.15.3 | 2 | 141 | 0 | 133 | 367.384 | 278.392 | 278.913 | 1.3172× | 58/0/134 | 0.0011× (Field CO) | 0.9981× | 69/7/116 | 0.9388× (Field BQ) |
| Imported | Additional | 8 | 3.13.18 | 1 | 69 | 27 | 0 | 1.239 | 170.293 | 106.903 | 0.0116× | 0/0/120 | 0.0025× (Further D) | 1.5930× | 53/18/49 | 0.8854× (Powers AA) |
| Imported | Additional | 8 | 3.13.18 | 2 | 69 | 27 | 0 | 1.242 | 171.930 | 107.659 | 0.0115× | 0/0/120 | 0.0024× (Original CI) | 1.5970× | 56/12/52 | 0.9662× (Further BD) |
| Imported | Additional | 8 | 3.15.3 | 1 | 72 | 26 | 0 | 1.075 | 194.095 | 125.668 | 0.0086× | 0/0/120 | 0.0018× (Further BT) | 1.5445× | 53/19/48 | 0.9427× (Older transfer BO) |
| Imported | Additional | 8 | 3.15.3 | 2 | 72 | 26 | 0 | 1.050 | 192.569 | 124.351 | 0.0084× | 0/0/120 | 0.0019× (Original CI) | 1.5486× | 67/13/40 | 0.9644× (Powers BO) |
| Imported | Additional | 4,096 | 3.13.18 | 1 | 104 | 0 | 103 | 1229.178 | 344.179 | 346.631 | 3.5461× | 86/0/34 | 0.0908× (Broader AA) | 0.9929× | 34/2/84 | 0.9059× (Further AM) |
| Imported | Additional | 4,096 | 3.13.18 | 2 | 104 | 0 | 104 | 1191.126 | 341.590 | 343.269 | 3.4699× | 84/0/36 | 0.0855× (Broader AA) | 0.9951× | 38/1/81 | 0.9662× (Further BW) |
| Imported | Additional | 4,096 | 3.15.3 | 1 | 104 | 0 | 103 | 912.006 | 359.676 | 361.498 | 2.5228× | 64/1/55 | 0.0850× (Broader AA) | 0.9950× | 45/1/74 | 0.9517× (Original BH) |
| Imported | Additional | 4,096 | 3.15.3 | 2 | 104 | 0 | 104 | 912.116 | 361.127 | 361.431 | 2.5236× | 65/0/55 | 0.0805× (Broader AA) | 0.9992× | 44/1/75 | 0.9505× (Original BH) |
| Imported | Other shapes | 8 | 3.13.18 | 1 | 39 | 0 | 0 | 0.925 | 122.568 | 123.600 | 0.0075× | 0/0/72 | 0.0025× (Relative CI) | 0.9917× | 17/11/44 | 0.9191× (Distant AE) |
| Imported | Other shapes | 8 | 3.13.18 | 2 | 38 | 0 | 0 | 0.933 | 122.303 | 124.086 | 0.0075× | 0/0/72 | 0.0031× (Distant BT) | 0.9856× | 22/16/34 | 0.7203× (Relative G) |
| Imported | Other shapes | 8 | 3.15.3 | 1 | 48 | 0 | 0 | 1.179 | 180.626 | 180.554 | 0.0065× | 0/0/72 | 0.0017× (Near BT) | 1.0004× | 22/11/39 | 0.9637× (Distant G) |
| Imported | Other shapes | 8 | 3.15.3 | 2 | 48 | 0 | 0 | 1.127 | 171.119 | 171.007 | 0.0066× | 0/0/72 | 0.0016× (Near BT) | 1.0007× | 27/8/37 | 0.9438× (Near BD) |
| Imported | Other shapes | 4,096 | 3.13.18 | 1 | 72 | 0 | 72 | 317.468 | 250.185 | 250.733 | 1.2662× | 44/0/28 | 0.4468× (Near BT) | 0.9978× | 29/0/43 | 0.9743× (Relative AE) |
| Imported | Other shapes | 4,096 | 3.13.18 | 2 | 72 | 0 | 72 | 316.049 | 254.808 | 256.632 | 1.2315× | 45/0/27 | 0.4485× (Relative BT) | 0.9929× | 20/1/51 | 0.8384× (Distant AA) |
| Imported | Other shapes | 4,096 | 3.15.3 | 1 | 72 | 0 | 72 | 355.813 | 274.532 | 275.209 | 1.2929× | 42/0/30 | 0.2564× (Near BT) | 0.9975× | 34/0/38 | 0.9371× (Relative CO) |
| Imported | Other shapes | 4,096 | 3.15.3 | 2 | 72 | 0 | 72 | 355.822 | 271.222 | 272.163 | 1.3074× | 41/0/31 | 0.2580× (Near BT) | 0.9965× | 27/0/45 | 0.9441× (Distant BU) |
| Imported | All | 8 | 3.13.18 | 1 | 154 | 51 | 0 | 0.960 | 106.225 | 71.935 | 0.0133× | 0/0/384 | 0.0025× (Relative CI) | 1.4767× | 132/74/178 | 0.8807× (Field CI) |
| Imported | All | 8 | 3.13.18 | 2 | 153 | 52 | 0 | 0.963 | 106.716 | 71.633 | 0.0134× | 0/0/384 | 0.0024× (Original CI) | 1.4898× | 153/87/144 | 0.7203× (Relative G) |
| Imported | All | 8 | 3.15.3 | 1 | 167 | 48 | 0 | 0.936 | 127.411 | 91.157 | 0.0103× | 0/0/384 | 0.0011× (Field CO) | 1.3977× | 148/92/144 | 0.8717× (Combined CO) |
| Imported | All | 8 | 3.15.3 | 2 | 168 | 50 | 0 | 0.919 | 125.281 | 88.269 | 0.0104× | 0/0/384 | 0.0013× (Field CO) | 1.4193× | 189/75/120 | 0.7895× (More combinations BW) |
| Imported | All | 4,096 | 3.13.18 | 1 | 317 | 0 | 308 | 658.005 | 290.611 | 291.779 | 2.2551× | 214/1/169 | 0.0014× (Field CO) | 0.9960× | 129/8/247 | 0.9059× (Further AM) |
| Imported | All | 4,096 | 3.13.18 | 2 | 317 | 0 | 309 | 641.162 | 290.263 | 291.511 | 2.1994× | 214/0/170 | 0.0014× (Field CO) | 0.9957× | 134/9/241 | 0.8384× (Distant AA) |
| Imported | All | 4,096 | 3.15.3 | 1 | 317 | 0 | 308 | 537.661 | 305.768 | 307.148 | 1.7505× | 162/1/221 | 0.0011× (Field CO) | 0.9955× | 145/10/229 | 0.8641× (Transfer AE) |
| Imported | All | 4,096 | 3.15.3 | 2 | 317 | 0 | 309 | 535.445 | 302.902 | 303.434 | 1.7646× | 164/0/220 | 0.0011× (Field CO) | 0.9982× | 140/8/236 | 0.9388× (Field BQ) |
| Empty | Selected | 8 | 3.13.18 | 1 | 29 | 23 | 0 | 97851.032 | 112223.706 | 108430.539 | 0.9024× | 3/0/28 | 0.5877× (More combinations AS) | 1.0350× | 22/0/9 | 0.7782× (More combinations AS) |
| Empty | Selected | 8 | 3.13.18 | 2 | 29 | 23 | 0 | 95361.500 | 105987.195 | 103095.989 | 0.9250× | 2/0/29 | 0.8152× (Expressions BO) | 1.0280× | 20/0/11 | 0.9279× (Transfer CR) |
| Empty | Selected | 8 | 3.15.3 | 1 | 29 | 21 | 0 | 100632.042 | 113264.590 | 111333.079 | 0.9039× | 0/0/31 | 0.6619× (Expressions BD) | 1.0173× | 22/0/9 | 0.6192× (Expressions BD) |
| Empty | Selected | 8 | 3.15.3 | 2 | 29 | 21 | 0 | 100024.367 | 113278.669 | 109252.603 | 0.9155× | 0/0/31 | 0.8149× (Transfer CO) | 1.0369× | 25/0/6 | 0.9625× (Expressions BO) |
| Empty | Selected | 4,096 | 3.13.18 | 1 | 31 | 0 | 29 | 96021.196 | 109747.608 | 110672.492 | 0.8676× | 0/0/31 | 0.7219× (Expressions BT) | 0.9916× | 14/0/17 | 0.8240× (Expressions BT) |
| Empty | Selected | 4,096 | 3.13.18 | 2 | 31 | 0 | 29 | 97626.633 | 111460.199 | 111801.078 | 0.8732× | 0/0/31 | 0.8164× (Expressions CR) | 0.9970× | 14/0/17 | 0.9474× (Field AS) |
| Empty | Selected | 4,096 | 3.15.3 | 1 | 31 | 0 | 29 | 99873.704 | 116290.575 | 116762.673 | 0.8554× | 0/0/31 | 0.7669× (Combined BJ) | 0.9960× | 13/0/18 | 0.8771× (Combined BJ) |
| Empty | Selected | 4,096 | 3.15.3 | 2 | 31 | 0 | 29 | 101081.981 | 117387.430 | 117644.021 | 0.8592× | 0/0/31 | 0.7529× (Combined R) | 0.9978× | 12/0/19 | 0.9158× (Routes CR) |
| Prepared | Selected | 8 | 3.13.18 | 1 | 29 | 23 | 0 | 41739.258 | 45596.258 | 43737.524 | 0.9543× | 5/0/26 | 0.8770× (Expressions BT) | 1.0425× | 27/0/4 | 0.9262× (Expressions BT) |
| Prepared | Selected | 8 | 3.13.18 | 2 | 29 | 23 | 0 | 41307.512 | 44441.125 | 42944.189 | 0.9619× | 5/0/26 | 0.8717× (Combined CI) | 1.0349× | 26/0/5 | 0.9398× (Expressions D) |
| Prepared | Selected | 8 | 3.15.3 | 1 | 29 | 21 | 0 | 41786.136 | 45542.778 | 44600.876 | 0.9369× | 1/0/30 | 0.8312× (Expressions AE) | 1.0211× | 21/0/10 | 0.9215× (Expressions BJ) |
| Prepared | Selected | 8 | 3.15.3 | 2 | 29 | 21 | 0 | 42714.630 | 46044.165 | 45158.579 | 0.9459× | 3/0/28 | 0.8861× (Expressions BD) | 1.0196× | 20/0/11 | 0.8933× (Expressions BT) |
| Prepared | Selected | 4,096 | 3.13.18 | 1 | 31 | 0 | 29 | 42790.944 | 46768.095 | 46291.185 | 0.9244× | 1/0/30 | 0.7916× (Combined AE) | 1.0103× | 15/0/16 | 0.8979× (Routes CO) |
| Prepared | Selected | 4,096 | 3.13.18 | 2 | 31 | 0 | 29 | 43030.473 | 45993.558 | 46856.476 | 0.9183× | 3/0/28 | 0.8112× (More combinations AE) | 0.9816× | 12/0/19 | 0.7985× (More combinations AE) |
| Prepared | Selected | 4,096 | 3.15.3 | 1 | 31 | 0 | 29 | 43186.593 | 46758.864 | 46466.179 | 0.9294× | 1/0/30 | 0.8453× (Expressions CR) | 1.0063× | 19/0/12 | 0.9068× (Routes BY) |
| Prepared | Selected | 4,096 | 3.15.3 | 2 | 31 | 0 | 29 | 43113.802 | 46175.203 | 46922.961 | 0.9188× | 2/0/29 | 0.7093× (Expressions BO) | 0.9841× | 16/0/15 | 0.7387× (Expressions BO) |

## Calls where the extra test changed the path

This descriptive split was added after seeing the results. It cannot predict a hit rate in a new program. It separates newly intercepted calls from the remainder of the 384 size-eight cases. All three times are mean per-program medians in microseconds.

| Python | Pass | New early exit | Cases | Direct µs | 0.43 µs | Trial µs | Direct / trial | 0.43 / trial |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 3.13.18 | 1 | Yes | 51 | 0.846 | 266.440 | 4.914 | 0.1721× | 54.2183× |
| 3.13.18 | 2 | Yes | 52 | 0.849 | 267.934 | 4.938 | 0.1720× | 54.2652× |
| 3.15.3 | 1 | Yes | 48 | 0.746 | 297.046 | 4.942 | 0.1509× | 60.1085× |
| 3.15.3 | 2 | Yes | 50 | 0.717 | 289.618 | 4.818 | 0.1488× | 60.1173× |
| 3.13.18 | 1 | No | 333 | 0.978 | 81.688 | 82.199 | 0.0119× | 0.9938× |
| 3.13.18 | 2 | No | 332 | 0.981 | 81.465 | 82.080 | 0.0120× | 0.9925× |
| 3.15.3 | 1 | No | 336 | 0.963 | 103.177 | 103.473 | 0.0093× | 0.9971× |
| 3.15.3 | 2 | No | 334 | 0.949 | 100.680 | 100.762 | 0.0094× | 0.9992× |

## Each in-memory group

These descriptive groups have 24 jobs each. Individual group results can differ from the totals used for the panel decision.

| Panel | Group | Size | Saved | Direct / trial | 0.43 / trial |
| --- | --- | ---: | ---: | ---: | ---: |
| Development | [Expressions](../../expressions/applications) | 8 | 3–5 | 0.0067–0.0091× | 1.2321–1.3894× |
| Development | [Expressions](../../expressions/applications) | 4,096 | 0–0 | 2.1881–3.3797× | 0.9947–1.0003× |
| Development | [Remainders](../../remainders/applications) | 8 | 1–1 | 0.0517–0.0530× | 1.7075–1.7547× |
| Development | [Remainders](../../remainders/applications) | 4,096 | 0–0 | 0.6981–0.9162× | 0.9932–0.9990× |
| Development | [Routes](../../routes/applications) | 8 | 6–7 | 0.0267–0.0491× | 4.3956–7.0593× |
| Development | [Routes](../../routes/applications) | 4,096 | 0–0 | 1.6300–1.8511× | 0.9906–0.9994× |
| Development | [Transfer](../../routes/transfer) | 8 | 5–6 | 0.0294–0.1978× | 3.8110–21.1436× |
| Development | [Transfer](../../routes/transfer) | 4,096 | 0–0 | 1.4847–1.7539× | 0.9880–1.0009× |
| Development | [Combined](../../combinations/applications) | 8 | 2–2 | 0.0140–0.0155× | 1.3098–1.3320× |
| Development | [Combined](../../combinations/applications) | 4,096 | 0–0 | 1.2923–1.5362× | 0.9900–0.9991× |
| Development | [Field](../../field/applications) | 8 | 1–1 | 0.0416–0.0609× | 1.2853–1.3956× |
| Development | [Field](../../field/applications) | 4,096 | 0–0 | 1.0524–1.0892× | 0.9963–1.0013× |
| Development | [More combinations](../../combinations/fresh) | 8 | 4–4 | 0.0901–0.1083× | 4.2389–4.3682× |
| Development | [More combinations](../../combinations/fresh) | 4,096 | 0–0 | 1.0260–1.0750× | 0.9975–1.0030× |
| Development | [Varied](../../plain-sums/transfer/applications) | 8 | 0–0 | 0.0606–0.0663× | 0.9926–1.0049× |
| Development | [Varied](../../plain-sums/transfer/applications) | 4,096 | 0–0 | 0.7784–0.8012× | 0.9968–1.0028× |
| Additional | [Original](../../applications) | 8 | 9–9 | 0.0066–0.0093× | 1.7804–1.8149× |
| Additional | [Original](../../applications) | 4,096 | 0–0 | 2.9811–4.5837× | 0.9878–0.9974× |
| Additional | [Older transfer](../../transfer) | 8 | 9–10 | 0.0092–0.0169× | 2.0715–2.4545× |
| Additional | [Older transfer](../../transfer) | 4,096 | 0–0 | 3.1906–5.0269× | 0.9909–0.9976× |
| Additional | [Further](../../further) | 8 | 5–5 | 0.0061–0.0095× | 1.4092–1.4408× |
| Additional | [Further](../../further) | 4,096 | 0–0 | 3.5647–5.1301× | 0.9869–0.9954× |
| Additional | [Broader](../../broader/applications) | 8 | 3–3 | 0.3994–0.4124× | 13.1522–15.1061× |
| Additional | [Broader](../../broader/applications) | 4,096 | 0–0 | 0.9636–1.1093× | 0.9968–1.0063× |
| Additional | [Powers](../../power-sums/applications) | 8 | 0–0 | 0.0067–0.0073× | 0.9917–1.0004× |
| Additional | [Powers](../../power-sums/applications) | 4,096 | 0–0 | 1.3744–1.4753× | 0.9941–1.0009× |
| Other shapes | [Relative](../../range-lengths/applications) | 8 | 0–0 | 0.0063–0.0074× | 0.9719–1.0025× |
| Other shapes | [Relative](../../range-lengths/applications) | 4,096 | 0–0 | 1.1284–1.2149× | 0.9903–0.9972× |
| Other shapes | [Near](../../plain-sums/applications) | 8 | 0–0 | 0.0061–0.0473× | 0.9936–1.0125× |
| Other shapes | [Near](../../plain-sums/applications) | 4,096 | 0–0 | 0.7585–0.9570× | 0.9931–1.0008× |
| Other shapes | [Distant](../../plain-sums/applications) | 8 | 0–0 | 0.0055–0.0068× | 0.9912–1.0031× |
| Other shapes | [Distant](../../plain-sums/applications) | 4,096 | 0–0 | 1.6275–1.9550× | 0.9950–0.9983× |
