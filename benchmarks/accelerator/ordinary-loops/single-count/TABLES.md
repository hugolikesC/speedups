# Recognising loops with one count

For each pass sum the per-program medians. Ratios divide this sum for a control by the same sum for the trial. Values above one favour the trial. An interval spans all four passes. A gain requires a ratio above 1.10 on every pass. One ratio below 1/1.10 triggers a loss flag. Comparisons use the integer totals before rounding.

The two required small-input comparisons **passed**. The cost limit across panels **passed**. See the [precommitted rule](PLAN.md). These decisions apply only to comparisons with 0.43.

Saved counts calls that would have reached the planner and now call the original function sooner. Selected is the fixed [31-program launch subset](SUBSET.md). The All panel includes three groups from the earlier short-span comparison, with the endpoint programs counted once at each origin.

| Boundary | Panel | Size | Cases | Saved | Direct / trial | vs direct | 0.43 / trial | vs 0.43 |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | --- |
| Imported | Development | 8 | 192 | 22–25 | 0.0211–0.0270× | Loss flag | 1.8132–2.1501× | Gain |
| Imported | Development | 4,096 | 192 | 0–0 | 1.2900–1.5624× | Gain | 0.9915–0.9982× | Mixed or small |
| Imported | Additional | 8 | 120 | 26–27 | 0.0085–0.0116× | Loss flag | 1.5381–1.6143× | Gain |
| Imported | Additional | 4,096 | 120 | 0–0 | 2.4810–3.5334× | Gain | 0.9929–0.9974× | Mixed or small |
| Imported | Other shapes | 8 | 72 | 0–0 | 0.0065–0.0076× | Loss flag | 0.9952–1.0217× | Mixed or small |
| Imported | Other shapes | 4,096 | 72 | 0–0 | 1.2168–1.3163× | Gain | 0.9927–0.9985× | Mixed or small |
| Imported | All | 8 | 384 | 48–52 | 0.0103–0.0134× | Loss flag | 1.4010–1.5290× | Gain |
| Imported | All | 4,096 | 384 | 0–0 | 1.7371–2.2358× | Gain | 0.9932–0.9972× | Mixed or small |
| Empty | Selected | 8 | 31 | 21–23 | 0.9179–0.9303× | Mixed or small | 1.0348–1.0492× | Mixed or small |
| Empty | Selected | 4,096 | 31 | 0–0 | 0.8587–0.8796× | Loss flag | 0.9808–1.0055× | Mixed or small |
| Prepared | Selected | 8 | 31 | 21–23 | 0.9411–0.9513× | Mixed or small | 1.0206–1.0363× | Mixed or small |
| Prepared | Selected | 4,096 | 31 | 0–0 | 0.9118–0.9236× | Mixed or small | 0.9917–1.0102× | Mixed or small |

## Timings in microseconds

Times are the mean per-program medians. Reads counts 0.43's calls to the planner. Shortcuts counts arithmetic replacements on both readers. Each comparison gives faster, tied and slower counts for the trial, followed by the lowest individual control/trial ratio.

| Boundary | Panel | Size | Python | Pass | Reads | Saved | Shortcuts | Direct µs | 0.43 µs | Trial µs | Direct / trial | vs direct | Worst | 0.43 / trial | vs 0.43 | Worst |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | --- | --- |
| Imported | Development | 8 | 3.13.18 | 1 | 46 | 24 | 0 | 0.798 | 60.120 | 30.206 | 0.0264× | 0/0/192 | 0.0029× (Combined CI) | 1.9903× | 62/58/72 | 0.9590× (Varied BU) |
| Imported | Development | 8 | 3.13.18 | 2 | 46 | 25 | 0 | 0.828 | 65.862 | 30.631 | 0.0270× | 0/0/192 | 0.0032× (Combined CI) | 2.1501× | 79/54/59 | 0.7728× (Remainders AM) |
| Imported | Development | 8 | 3.15.3 | 1 | 47 | 22 | 0 | 0.770 | 65.541 | 36.146 | 0.0213× | 0/0/192 | 0.0011× (Field CO) | 1.8132× | 95/53/44 | 0.9268× (Expressions BY) |
| Imported | Development | 8 | 3.15.3 | 2 | 48 | 24 | 0 | 0.763 | 68.587 | 36.161 | 0.0211× | 0/0/192 | 0.0011× (Field CO) | 1.8967× | 86/36/70 | 0.9552× (Field BO) |
| Imported | Development | 4,096 | 3.13.18 | 1 | 141 | 0 | 133 | 429.721 | 274.557 | 275.047 | 1.5624× | 77/0/115 | 0.0014× (Field CO) | 0.9982× | 85/6/101 | 0.9550× (Expressions G) |
| Imported | Development | 4,096 | 3.13.18 | 2 | 141 | 0 | 133 | 440.693 | 289.593 | 290.158 | 1.5188× | 75/0/117 | 0.0014× (Field CO) | 0.9981× | 94/5/93 | 0.8412× (Expressions V) |
| Imported | Development | 4,096 | 3.15.3 | 1 | 141 | 0 | 133 | 376.043 | 285.720 | 288.162 | 1.3050× | 55/0/137 | 0.0011× (Field CO) | 0.9915× | 69/3/120 | 0.6034× (Combined BT) |
| Imported | Development | 4,096 | 3.15.3 | 2 | 141 | 0 | 133 | 368.863 | 285.370 | 285.934 | 1.2900× | 54/1/137 | 0.0013× (Field CO) | 0.9980× | 85/7/100 | 0.9077× (Expressions CJ) |
| Imported | Additional | 8 | 3.13.18 | 1 | 69 | 27 | 0 | 1.236 | 170.255 | 106.980 | 0.0116× | 0/0/120 | 0.0024× (Further D) | 1.5915× | 46/15/59 | 0.9606× (Broader AM) |
| Imported | Additional | 8 | 3.13.18 | 2 | 69 | 27 | 0 | 1.276 | 178.416 | 110.525 | 0.0115× | 0/0/120 | 0.0025× (Further BT) | 1.6143× | 57/17/46 | 0.8838× (Powers R) |
| Imported | Additional | 8 | 3.15.3 | 1 | 72 | 26 | 0 | 1.076 | 192.589 | 125.212 | 0.0086× | 0/0/120 | 0.0018× (Further BT) | 1.5381× | 66/15/39 | 0.9543× (Powers R) |
| Imported | Additional | 8 | 3.15.3 | 2 | 72 | 26 | 0 | 1.100 | 202.894 | 129.568 | 0.0085× | 0/0/120 | 0.0020× (Further D) | 1.5659× | 59/16/45 | 0.8727× (Further V) |
| Imported | Additional | 4,096 | 3.13.18 | 1 | 104 | 0 | 103 | 1210.376 | 341.250 | 342.550 | 3.5334× | 85/0/35 | 0.0888× (Broader AA) | 0.9962× | 49/0/71 | 0.9339× (Older transfer BJ) |
| Imported | Additional | 4,096 | 3.13.18 | 2 | 104 | 0 | 104 | 1242.471 | 362.790 | 363.892 | 3.4144× | 84/0/36 | 0.0771× (Broader AA) | 0.9970× | 51/0/69 | 0.8857× (Original AA) |
| Imported | Additional | 4,096 | 3.15.3 | 1 | 104 | 0 | 103 | 919.687 | 368.049 | 370.685 | 2.4810× | 62/0/58 | 0.0847× (Broader AA) | 0.9929× | 45/0/75 | 0.8737× (Powers BO) |
| Imported | Additional | 4,096 | 3.15.3 | 2 | 104 | 0 | 104 | 919.674 | 366.289 | 367.261 | 2.5041× | 60/0/60 | 0.0801× (Broader AA) | 0.9974× | 40/1/79 | 0.9383× (Broader D) |
| Imported | Other shapes | 8 | 3.13.18 | 1 | 39 | 0 | 0 | 0.923 | 125.954 | 126.199 | 0.0073× | 0/0/72 | 0.0021× (Relative CI) | 0.9981× | 24/12/36 | 0.9509× (Relative V) |
| Imported | Other shapes | 8 | 3.13.18 | 2 | 38 | 0 | 0 | 0.991 | 133.805 | 130.958 | 0.0076× | 0/0/72 | 0.0031× (Distant BT) | 1.0217× | 27/13/32 | 0.8225× (Distant BP) |
| Imported | Other shapes | 8 | 3.15.3 | 1 | 48 | 0 | 0 | 1.120 | 170.705 | 170.619 | 0.0066× | 0/0/72 | 0.0017× (Near BT) | 1.0005× | 29/10/33 | 0.9652× (Near CR) |
| Imported | Other shapes | 8 | 3.15.3 | 2 | 48 | 0 | 0 | 1.136 | 173.519 | 174.362 | 0.0065× | 0/0/72 | 0.0017× (Near BY) | 0.9952× | 28/7/37 | 0.9426× (Relative G) |
| Imported | Other shapes | 4,096 | 3.13.18 | 1 | 72 | 0 | 72 | 322.833 | 253.843 | 254.796 | 1.2670× | 46/0/26 | 0.4397× (Near BT) | 0.9963× | 30/1/41 | 0.9573× (Distant D) |
| Imported | Other shapes | 4,096 | 3.13.18 | 2 | 72 | 0 | 72 | 339.079 | 276.631 | 278.658 | 1.2168× | 43/0/29 | 0.4221× (Near CI) | 0.9927× | 28/0/44 | 0.7997× (Near CI) |
| Imported | Other shapes | 4,096 | 3.15.3 | 1 | 72 | 0 | 72 | 358.837 | 272.195 | 272.600 | 1.3163× | 43/0/29 | 0.2658× (Near BT) | 0.9985× | 31/2/39 | 0.9000× (Near V) |
| Imported | Other shapes | 4,096 | 3.15.3 | 2 | 72 | 0 | 72 | 357.096 | 277.763 | 279.642 | 1.2770× | 40/0/32 | 0.2644× (Near BT) | 0.9933× | 23/0/49 | 0.8651× (Near BO) |
| Imported | All | 8 | 3.13.18 | 1 | 154 | 51 | 0 | 0.958 | 106.881 | 72.197 | 0.0133× | 0/0/384 | 0.0021× (Relative CI) | 1.4804× | 132/85/167 | 0.9509× (Relative V) |
| Imported | All | 8 | 3.13.18 | 2 | 153 | 52 | 0 | 0.998 | 113.775 | 74.409 | 0.0134× | 0/0/384 | 0.0025× (Further BT) | 1.5290× | 163/84/137 | 0.7728× (Remainders AM) |
| Imported | All | 8 | 3.15.3 | 1 | 167 | 48 | 0 | 0.931 | 124.962 | 89.193 | 0.0104× | 0/0/384 | 0.0011× (Field CO) | 1.4010× | 190/78/116 | 0.9268× (Expressions BY) |
| Imported | All | 8 | 3.15.3 | 2 | 168 | 50 | 0 | 0.938 | 130.233 | 91.263 | 0.0103× | 0/0/384 | 0.0011× (Field CO) | 1.4270× | 173/59/152 | 0.8727× (Further V) |
| Imported | All | 4,096 | 3.13.18 | 1 | 317 | 0 | 308 | 653.634 | 291.514 | 292.345 | 2.2358× | 208/0/176 | 0.0014× (Field CO) | 0.9972× | 164/7/213 | 0.9339× (Older transfer BJ) |
| Imported | All | 4,096 | 3.13.18 | 2 | 317 | 0 | 309 | 672.196 | 310.037 | 311.044 | 2.1611× | 202/0/182 | 0.0014× (Field CO) | 0.9968× | 173/5/206 | 0.7997× (Near CI) |
| Imported | All | 4,096 | 3.15.3 | 1 | 317 | 0 | 308 | 542.706 | 308.912 | 311.033 | 1.7449× | 160/0/224 | 0.0011× (Field CO) | 0.9932× | 145/5/234 | 0.6034× (Combined BT) |
| Imported | All | 4,096 | 3.15.3 | 2 | 317 | 0 | 309 | 538.785 | 309.231 | 310.169 | 1.7371× | 154/1/229 | 0.0013× (Field CO) | 0.9970× | 148/8/228 | 0.8651× (Near BO) |
| Empty | Selected | 8 | 3.13.18 | 1 | 29 | 23 | 0 | 96146.796 | 108384.495 | 104743.828 | 0.9179× | 1/0/30 | 0.7680× (More combinations G) | 1.0348× | 25/0/6 | 0.9505× (Transfer CI) |
| Empty | Selected | 8 | 3.13.18 | 2 | 29 | 23 | 0 | 95799.659 | 108047.345 | 102975.823 | 0.9303× | 1/0/30 | 0.8742× (Routes CO) | 1.0492× | 24/0/7 | 0.9409× (Remainders BU) |
| Empty | Selected | 8 | 3.15.3 | 1 | 29 | 21 | 0 | 100822.784 | 112808.909 | 108565.051 | 0.9287× | 2/0/29 | 0.8209× (Transfer CI) | 1.0391× | 24/0/7 | 0.9698× (Remainders BU) |
| Empty | Selected | 8 | 3.15.3 | 2 | 29 | 21 | 0 | 100385.997 | 113004.109 | 108330.348 | 0.9267× | 2/0/29 | 0.8432× (Expressions AE) | 1.0431× | 25/0/6 | 0.9215× (Expressions AE) |
| Empty | Selected | 4,096 | 3.13.18 | 1 | 31 | 0 | 29 | 96416.433 | 109608.114 | 110286.540 | 0.8742× | 0/0/31 | 0.7689× (Expressions BT) | 0.9938× | 13/0/18 | 0.8728× (Expressions BT) |
| Empty | Selected | 4,096 | 3.13.18 | 2 | 31 | 0 | 29 | 97535.793 | 111003.224 | 110887.284 | 0.8796× | 0/0/31 | 0.7804× (Transfer CI) | 1.0010× | 19/0/12 | 0.8902× (Expressions D) |
| Empty | Selected | 4,096 | 3.15.3 | 1 | 31 | 0 | 29 | 100914.817 | 115263.656 | 117519.777 | 0.8587× | 0/0/31 | 0.7987× (Expressions BO) | 0.9808× | 12/0/19 | 0.8861× (Routes CJ) |
| Empty | Selected | 4,096 | 3.15.3 | 2 | 31 | 0 | 29 | 101936.293 | 117470.715 | 116830.058 | 0.8725× | 0/0/31 | 0.8037× (Expressions D) | 1.0055× | 16/0/15 | 0.9181× (Transfer CJ) |
| Prepared | Selected | 8 | 3.13.18 | 1 | 29 | 23 | 0 | 41098.773 | 44964.708 | 43634.003 | 0.9419× | 1/0/30 | 0.7883× (Expressions BT) | 1.0305× | 25/0/6 | 0.9418× (Expressions AE) |
| Prepared | Selected | 8 | 3.13.18 | 2 | 29 | 23 | 0 | 41428.248 | 45129.769 | 43547.594 | 0.9513× | 2/0/29 | 0.7684× (Expressions BH) | 1.0363× | 25/0/6 | 0.9200× (Expressions BH) |
| Prepared | Selected | 8 | 3.15.3 | 1 | 29 | 21 | 0 | 41403.575 | 44548.509 | 43648.755 | 0.9486× | 1/0/30 | 0.9032× (Transfer CI) | 1.0206× | 22/0/9 | 0.9560× (Remainders BU) |
| Prepared | Selected | 8 | 3.15.3 | 2 | 29 | 21 | 0 | 42249.544 | 45947.179 | 44891.612 | 0.9411× | 3/0/28 | 0.7616× (More combinations BT) | 1.0235× | 23/0/8 | 0.8408× (Expressions AE) |
| Prepared | Selected | 4,096 | 3.13.18 | 1 | 31 | 0 | 29 | 42475.370 | 45603.829 | 45986.771 | 0.9236× | 0/0/31 | 0.8551× (Transfer CI) | 0.9917× | 9/0/22 | 0.9380× (More combinations G) |
| Prepared | Selected | 4,096 | 3.13.18 | 2 | 31 | 0 | 29 | 41387.561 | 45098.456 | 45392.567 | 0.9118× | 1/0/30 | 0.5944× (Combined BJ) | 0.9935× | 18/0/13 | 0.6712× (Combined BJ) |
| Prepared | Selected | 4,096 | 3.15.3 | 1 | 31 | 0 | 29 | 42543.402 | 46383.202 | 46256.923 | 0.9197× | 3/0/28 | 0.7975× (Transfer CI) | 1.0027× | 16/0/15 | 0.8999× (Transfer CI) |
| Prepared | Selected | 4,096 | 3.15.3 | 2 | 31 | 0 | 29 | 42804.440 | 47328.630 | 46851.206 | 0.9136× | 2/0/29 | 0.7860× (Expressions BJ) | 1.0102× | 15/0/16 | 0.9106× (More combinations BT) |

## Calls where the extra test changed the path

This descriptive split was added after seeing the results. It cannot predict a hit rate in a new program. It separates newly intercepted calls from the remainder of the 384 size-eight cases. All three times are mean per-program medians in microseconds.

| Python | Pass | New early exit | Cases | Direct µs | 0.43 µs | Trial µs | Direct / trial | 0.43 / trial |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 3.13.18 | 1 | Yes | 51 | 0.838 | 268.332 | 4.855 | 0.1726× | 55.2654× |
| 3.13.18 | 2 | Yes | 52 | 0.892 | 292.525 | 5.285 | 0.1687× | 55.3468× |
| 3.15.3 | 1 | Yes | 48 | 0.743 | 292.010 | 4.834 | 0.1537× | 60.4048× |
| 3.15.3 | 2 | Yes | 50 | 0.752 | 307.348 | 5.130 | 0.1465× | 59.9131× |
| 3.13.18 | 1 | No | 333 | 0.976 | 82.154 | 82.510 | 0.0118× | 0.9957× |
| 3.13.18 | 2 | No | 332 | 1.015 | 85.777 | 85.236 | 0.0119× | 1.0064× |
| 3.15.3 | 1 | No | 336 | 0.958 | 101.098 | 101.244 | 0.0095× | 0.9986× |
| 3.15.3 | 2 | No | 334 | 0.966 | 103.718 | 104.157 | 0.0093× | 0.9958× |

## Each in-memory group

These descriptive groups have 24 jobs each. Individual group results can differ from the totals used for the panel decision.

| Panel | Group | Size | Saved | Direct / trial | 0.43 / trial |
| --- | --- | ---: | ---: | ---: | ---: |
| Development | [Expressions](../expressions/applications) | 8 | 3–5 | 0.0067–0.0093× | 1.2305–1.4032× |
| Development | [Expressions](../expressions/applications) | 4,096 | 0–0 | 2.1369–3.3466× | 0.9868–1.0003× |
| Development | [Remainders](../remainders/applications) | 8 | 1–1 | 0.0530–0.0557× | 1.7565–1.8257× |
| Development | [Remainders](../remainders/applications) | 4,096 | 0–0 | 0.6888–0.9071× | 0.9932–0.9959× |
| Development | [Routes](../routes/applications) | 8 | 6–7 | 0.0280–0.0498× | 4.3585–7.5078× |
| Development | [Routes](../routes/applications) | 4,096 | 0–0 | 1.6053–1.8408× | 0.9916–1.0004× |
| Development | [Transfer](../routes/transfer) | 8 | 5–6 | 0.0315–0.1948× | 4.0540–21.4713× |
| Development | [Transfer](../routes/transfer) | 4,096 | 0–0 | 1.3884–1.7329× | 0.9870–0.9979× |
| Development | [Combined](../combinations/applications) | 8 | 2–2 | 0.0135–0.0158× | 1.3036–1.3527× |
| Development | [Combined](../combinations/applications) | 4,096 | 0–0 | 1.2731–1.5315× | 0.9677–1.0083× |
| Development | [Field](../field/applications) | 8 | 1–1 | 0.0427–0.0610× | 1.3141–1.4226× |
| Development | [Field](../field/applications) | 4,096 | 0–0 | 1.0601–1.0823× | 0.9962–1.0135× |
| Development | [More combinations](../combinations/fresh) | 8 | 4–4 | 0.0478–0.1063× | 2.7230–5.5505× |
| Development | [More combinations](../combinations/fresh) | 4,096 | 0–0 | 1.0196–1.0737× | 0.9913–1.0013× |
| Development | [Varied](../plain-sums/transfer/applications) | 8 | 0–0 | 0.0530–0.0659× | 0.9387–1.0126× |
| Development | [Varied](../plain-sums/transfer/applications) | 4,096 | 0–0 | 0.7706–0.9465× | 0.9992–1.0176× |
| Additional | [Original](../applications) | 8 | 9–9 | 0.0065–0.0093× | 1.7829–1.8032× |
| Additional | [Original](../applications) | 4,096 | 0–0 | 2.9312–4.6609× | 0.9923–1.0047× |
| Additional | [Older transfer](../transfer) | 8 | 9–10 | 0.0093–0.0166× | 2.0501–2.4924× |
| Additional | [Older transfer](../transfer) | 4,096 | 0–0 | 3.1884–4.9540× | 0.9917–1.0035× |
| Additional | [Further](../further) | 8 | 5–5 | 0.0059–0.0094× | 1.3758–1.4392× |
| Additional | [Further](../further) | 4,096 | 0–0 | 3.2677–5.1164× | 0.9831–0.9999× |
| Additional | [Broader](../broader/applications) | 8 | 3–3 | 0.4040–0.4265× | 13.1091–14.5677× |
| Additional | [Broader](../broader/applications) | 4,096 | 0–0 | 0.9786–1.0402× | 0.9977–0.9997× |
| Additional | [Powers](../power-sums/applications) | 8 | 0–0 | 0.0065–0.0073× | 0.9923–0.9970× |
| Additional | [Powers](../power-sums/applications) | 4,096 | 0–0 | 1.3708–1.4838× | 0.9882–1.0028× |
| Other shapes | [Relative](../range-lengths/applications) | 8 | 0–0 | 0.0064–0.0076× | 0.9873–0.9994× |
| Other shapes | [Relative](../range-lengths/applications) | 4,096 | 0–0 | 1.1378–1.2233× | 0.9950–1.0014× |
| Other shapes | [Near](../plain-sums/applications) | 8 | 0–0 | 0.0062–0.0464× | 0.9924–1.0198× |
| Other shapes | [Near](../plain-sums/applications) | 4,096 | 0–0 | 0.7496–0.9619× | 0.9861–0.9982× |
| Other shapes | [Distant](../plain-sums/applications) | 8 | 0–0 | 0.0056–0.0067× | 0.9994–1.0333× |
| Other shapes | [Distant](../plain-sums/applications) | 4,096 | 0–0 | 1.6185–1.9670× | 0.9944–0.9972× |
