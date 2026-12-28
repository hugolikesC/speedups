# Hybrid on known wide-query applications

This [follow-up](STUDY.md) uses previously published cases. The historical group names include test and sealed. All four groups were known before Hybrid. Each timing includes a fresh engine, every ordered response and release. One warm pass is excluded. The eight scored rounds balance positions and ordered neighbors within each stream.

Control is application-specific on test, project and sealed. Development combines checked Python on 24 streams with direct application code on 26. Individual programs have different costs and some repeat with another seed. Sums weight longer jobs more heavily.

## Sums of per-stream medians in milliseconds

| Group | CPython | Streams | NativeDirect | Masked | A | B | D | E | Hybrid | Control |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| test | [3.13.18](test-313.json) | 22 | 338.9835 | 212.8545 | 201.5398 | 183.1461 | 214.3045 | 183.6492 | 184.7157 | 85.1058 |
| test | [3.15.3](test-315.json) | 22 | 314.0201 | 207.5247 | 196.0886 | 175.2980 | 207.3364 | 172.7327 | 178.8139 | 78.6199 |
| project | [3.13.18](project-313.json) | 1 | 12.8647 | 7.3919 | 7.2869 | 7.1136 | 7.5226 | 7.2741 | 7.4790 | 1.7153 |
| project | [3.15.3](project-315.json) | 1 | 12.2490 | 7.0348 | 6.9773 | 6.7524 | 7.2574 | 6.8770 | 7.1010 | 1.4850 |
| sealed | [3.13.18](sealed-313.json) | 6 | 49.6609 | 37.2685 | 36.1962 | 32.1227 | 37.3259 | 33.5201 | 34.1707 | 17.8408 |
| sealed | [3.15.3](sealed-315.json) | 6 | 47.3380 | 35.3018 | 34.7933 | 30.9082 | 35.8079 | 31.9495 | 34.2002 | 15.2640 |
| development | [3.13.18](development-313.json) | 50 | 368.9493 | 224.1608 | 225.9906 | 226.6614 | 224.9293 | 231.7894 | 234.0592 | 509.7591 |
| development | [3.15.3](development-315.json) | 50 | 316.2021 | 193.9127 | 194.6011 | 197.0149 | 195.7815 | 199.7534 | 203.2816 | 424.8017 |

## Hybrid against each alternative

The ratio divides the baseline sum by the Hybrid sum. Values above one favor Hybrid. Min and max are individual stream ratios in the same direction. Strict counts use unrounded times.

| Group | CPython | Baseline | Ratio | Wins | Ties | Losses | Min | Max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| test | 3.13.18 | NativeDirect | 1.8352× | 22 | 0 | 0 | 1.0170× | 4.1881× |
| test | 3.13.18 | Masked | 1.1523× | 17 | 0 | 5 | 0.9637× | 1.6473× |
| test | 3.13.18 | A | 1.0911× | 11 | 0 | 11 | 0.9605× | 1.5262× |
| test | 3.13.18 | B | 0.9915× | 5 | 0 | 17 | 0.8618× | 1.1586× |
| test | 3.13.18 | D | 1.1602× | 18 | 0 | 4 | 0.9506× | 1.6676× |
| test | 3.13.18 | E | 0.9942× | 3 | 0 | 19 | 0.8918× | 1.2269× |
| test | 3.13.18 | Control | 0.4607× | 0 | 0 | 22 | 0.1359× | 0.7996× |
| test | 3.15.3 | NativeDirect | 1.7561× | 21 | 0 | 1 | 0.9895× | 3.7610× |
| test | 3.15.3 | Masked | 1.1606× | 20 | 0 | 2 | 0.9257× | 1.6655× |
| test | 3.15.3 | A | 1.0966× | 15 | 0 | 7 | 0.9098× | 1.4139× |
| test | 3.15.3 | B | 0.9803× | 4 | 0 | 18 | 0.8928× | 1.2355× |
| test | 3.15.3 | D | 1.1595× | 17 | 0 | 5 | 0.9188× | 1.6353× |
| test | 3.15.3 | E | 0.9660× | 2 | 0 | 20 | 0.8395× | 1.0727× |
| test | 3.15.3 | Control | 0.4397× | 0 | 0 | 22 | 0.1216× | 0.8014× |
| project | 3.13.18 | NativeDirect | 1.7201× | 1 | 0 | 0 | 1.7201× | 1.7201× |
| project | 3.13.18 | Masked | 0.9883× | 0 | 0 | 1 | 0.9883× | 0.9883× |
| project | 3.13.18 | A | 0.9743× | 0 | 0 | 1 | 0.9743× | 0.9743× |
| project | 3.13.18 | B | 0.9511× | 0 | 0 | 1 | 0.9511× | 0.9511× |
| project | 3.13.18 | D | 1.0058× | 1 | 0 | 0 | 1.0058× | 1.0058× |
| project | 3.13.18 | E | 0.9726× | 0 | 0 | 1 | 0.9726× | 0.9726× |
| project | 3.13.18 | Control | 0.2293× | 0 | 0 | 1 | 0.2293× | 0.2293× |
| project | 3.15.3 | NativeDirect | 1.7250× | 1 | 0 | 0 | 1.7250× | 1.7250× |
| project | 3.15.3 | Masked | 0.9907× | 0 | 0 | 1 | 0.9907× | 0.9907× |
| project | 3.15.3 | A | 0.9826× | 0 | 0 | 1 | 0.9826× | 0.9826× |
| project | 3.15.3 | B | 0.9509× | 0 | 0 | 1 | 0.9509× | 0.9509× |
| project | 3.15.3 | D | 1.0220× | 1 | 0 | 0 | 1.0220× | 1.0220× |
| project | 3.15.3 | E | 0.9685× | 0 | 0 | 1 | 0.9685× | 0.9685× |
| project | 3.15.3 | Control | 0.2091× | 0 | 0 | 1 | 0.2091× | 0.2091× |
| sealed | 3.13.18 | NativeDirect | 1.4533× | 6 | 0 | 0 | 1.3012× | 2.3446× |
| sealed | 3.13.18 | Masked | 1.0907× | 5 | 0 | 1 | 0.9827× | 1.6813× |
| sealed | 3.13.18 | A | 1.0593× | 4 | 0 | 2 | 0.9832× | 1.5700× |
| sealed | 3.13.18 | B | 0.9401× | 2 | 0 | 4 | 0.9144× | 1.0294× |
| sealed | 3.13.18 | D | 1.0923× | 5 | 0 | 1 | 0.9844× | 1.7219× |
| sealed | 3.13.18 | E | 0.9810× | 0 | 0 | 6 | 0.9487× | 0.9909× |
| sealed | 3.13.18 | Control | 0.5221× | 2 | 0 | 4 | 0.3573× | 1.2018× |
| sealed | 3.15.3 | NativeDirect | 1.3841× | 6 | 0 | 0 | 1.2658× | 2.0802× |
| sealed | 3.15.3 | Masked | 1.0322× | 2 | 0 | 4 | 0.9116× | 1.4905× |
| sealed | 3.15.3 | A | 1.0173× | 2 | 0 | 4 | 0.9004× | 1.3796× |
| sealed | 3.15.3 | B | 0.9037× | 0 | 0 | 6 | 0.8342× | 0.9391× |
| sealed | 3.15.3 | D | 1.0470× | 2 | 0 | 4 | 0.9645× | 1.5350× |
| sealed | 3.15.3 | E | 0.9342× | 0 | 0 | 6 | 0.8700× | 0.9536× |
| sealed | 3.15.3 | Control | 0.4463× | 0 | 0 | 6 | 0.2994× | 0.9519× |
| development | 3.13.18 | NativeDirect | 1.5763× | 38 | 0 | 12 | 0.8044× | 17.1649× |
| development | 3.13.18 | Masked | 0.9577× | 15 | 0 | 35 | 0.9016× | 1.0928× |
| development | 3.13.18 | A | 0.9655× | 16 | 0 | 34 | 0.9015× | 1.1070× |
| development | 3.13.18 | B | 0.9684× | 11 | 0 | 39 | 0.8572× | 1.0876× |
| development | 3.13.18 | D | 0.9610× | 18 | 0 | 32 | 0.9065× | 1.0960× |
| development | 3.13.18 | E | 0.9903× | 8 | 0 | 42 | 0.8803× | 1.1209× |
| development | 3.13.18 | Control | 2.1779× | 24 | 0 | 26 | 0.0654× | 12.9416× |
| development | 3.15.3 | NativeDirect | 1.5555× | 37 | 0 | 13 | 0.8152× | 15.8552× |
| development | 3.15.3 | Masked | 0.9539× | 14 | 0 | 36 | 0.8724× | 1.0864× |
| development | 3.15.3 | A | 0.9573× | 17 | 0 | 33 | 0.7813× | 1.1562× |
| development | 3.15.3 | B | 0.9692× | 14 | 0 | 36 | 0.8955× | 1.1093× |
| development | 3.15.3 | D | 0.9631× | 19 | 0 | 31 | 0.8822× | 1.1270× |
| development | 3.15.3 | E | 0.9826× | 3 | 0 | 47 | 0.9096× | 1.0124× |
| development | 3.15.3 | Control | 2.0897× | 24 | 0 | 26 | 0.0683× | 12.5882× |

## Every stream where another method was faster

Each row lists every faster method and the exact difference in median nanoseconds.

| Group | CPython | Stream | Hybrid ns | Faster by (ns) |
|---|---:|---:|---:|---:|
| test | 3.13.18 | I/print-manual/592217 | 4,425,042 | B by 261,271 · E by 195,438 · Control by 1,828,209 |
| test | 3.13.18 | I/print-manual/862117 | 5,153,729 | B by 263,770.5 · E by 102,396 · Control by 2,181,520.5 |
| test | 3.13.18 | J/asset-build-plan/592217 | 5,300,396 | B by 2,896 · E by 118,021 · Control by 1,325,687.5 |
| test | 3.13.18 | J/asset-build-plan/862117 | 5,508,063 | A by 53,521.5 · B by 245,750.5 · E by 253,042.5 · Control by 1,563,875 |
| test | 3.13.18 | K/supplier-quotes/592217 | 7,060,729.5 | Masked by 49,417 · A by 279,104 · B by 86,833.5 · E by 366,355 · Control by 3,324,021.5 |
| test | 3.13.18 | K/supplier-quotes/862117 | 6,595,666.5 | A by 229,478.5 · B by 85,104.5 · E by 329,895.5 · Control by 3,067,854 |
| test | 3.13.18 | L/bike-dock-heatmap/592217 | 14,296,354 | Masked by 114,020.5 · A by 152,812.5 · B by 491,500 · D by 705,979 · E by 409,896 · Control by 5,088,145.5 |
| test | 3.13.18 | L/bike-dock-heatmap/862117 | 13,987,125 | Masked by 324,979 · A by 196,708 · B by 195,396 · D by 389,646.5 · E by 317,875 · Control by 5,636,791.5 |
| test | 3.13.18 | M/arrangement-preview/592217 | 7,702,666.5 | B by 77,666.5 · E by 71,291.5 · Control by 3,976,521 |
| test | 3.13.18 | M/arrangement-preview/862117 | 8,388,667 | B by 169,709 · E by 401,687.5 · Control by 4,456,854.5 |
| test | 3.13.18 | N/room-search/592217 | 17,461,229 | A by 5,583 · B by 240,333.5 · E by 174,708 · Control by 14,986,416.5 |
| test | 3.13.18 | N/room-search/862117 | 18,255,917 | A by 452,667 · Control by 15,775,187.5 |
| test | 3.13.18 | O/kit-availability/592217 | 5,903,083.5 | B by 815,771 · E by 638,646 · Control by 3,490,917 |
| test | 3.13.18 | O/kit-availability/862117 | 5,227,250 | B by 275,375 · E by 192,437.5 · Control by 3,001,916.5 |
| test | 3.13.18 | P/transit-board/592217 | 4,741,000.5 | Masked by 172,062.5 · A by 148,083.5 · B by 153,438 · D by 110,605 · E by 187,250.5 · Control by 2,347,396.5 |
| test | 3.13.18 | P/transit-board/862117 | 4,527,458.5 | Masked by 139,917.5 · D by 93,792.5 · E by 164,979.5 · Control by 2,224,271 |
| test | 3.13.18 | Q/rain-gauge-map/592217 | 5,503,874.5 | B by 293,728.5 · E by 350,957.5 · Control by 1,103,208 |
| test | 3.13.18 | Q/rain-gauge-map/862117 | 5,580,437.5 | A by 13,896 · B by 362,354 · E by 252,000.5 · Control by 1,269,312 |
| test | 3.13.18 | R/handbook-localization/592217 | 9,073,729 | Control by 5,696,666.5 |
| test | 3.13.18 | R/handbook-localization/862117 | 9,032,771.5 | Control by 6,019,813 |
| test | 3.13.18 | S/stencil-contact-sheet/592217 | 11,054,083.5 | A by 390,437.5 · E by 114,812.5 · Control by 5,657,354 |
| test | 3.13.18 | S/stencil-contact-sheet/862117 | 9,936,458 | A by 24,416 · B by 54,562.5 · E by 71,395.5 · Control by 5,587,979 |
| test | 3.15.3 | I/print-manual/592217 | 5,662,646 | B by 415,062.5 · E by 908,604.5 · Control by 2,650,583.5 |
| test | 3.15.3 | I/print-manual/862117 | 4,890,625.5 | B by 208,313 · E by 195,021.5 · Control by 2,062,438 |
| test | 3.15.3 | J/asset-build-plan/592217 | 4,563,791.5 | B by 74,708 · E by 187,000 · Control by 1,158,478.5 |
| test | 3.15.3 | J/asset-build-plan/862117 | 5,133,813 | A by 97,437.5 · B by 410,813.5 · E by 242,854.5 · Control by 1,417,458.5 |
| test | 3.15.3 | K/supplier-quotes/592217 | 8,814,833.5 | Masked by 654,625 · A by 795,396 · B by 499,542 · Control by 5,336,750 |
| test | 3.15.3 | K/supplier-quotes/862117 | 5,980,104 | A by 125,666.5 · B by 32,583.5 · E by 204,645.5 · Control by 3,008,041 |
| test | 3.15.3 | L/bike-dock-heatmap/592217 | 14,008,979 | Masked by 376,999.5 · B by 643,187.5 · D by 405,666.5 · E by 252,229.5 · Control by 5,353,478.5 |
| test | 3.15.3 | L/bike-dock-heatmap/862117 | 14,022,416.5 | NativeDirect by 147,542 · A by 122,125.5 · E by 267,083.5 · Control by 5,490,104 |
| test | 3.15.3 | M/arrangement-preview/592217 | 8,689,624.5 | Control by 4,445,145.5 |
| test | 3.15.3 | M/arrangement-preview/862117 | 8,626,688 | B by 304,833.5 · E by 434,188 · Control by 4,761,813 |
| test | 3.15.3 | N/room-search/592217 | 16,851,229 | A by 437,479 · B by 1,030,771 · D by 234,250 · E by 728,104 · Control by 14,802,166.5 |
| test | 3.15.3 | N/room-search/862117 | 16,530,333 | A by 293,541 · B by 327,999.5 · E by 384,020.5 · Control by 14,439,958 |
| test | 3.15.3 | O/kit-availability/592217 | 5,496,000 | B by 589,291.5 · E by 530,000.5 · Control by 3,434,708 |
| test | 3.15.3 | O/kit-availability/862117 | 4,841,229 | B by 368,937.5 · E by 433,562.5 · Control by 3,013,999.5 |
| test | 3.15.3 | P/transit-board/592217 | 4,574,708.5 | B by 105,063 · D by 371,271.5 · E by 344,021 · Control by 2,784,104.5 |
| test | 3.15.3 | P/transit-board/862117 | 4,351,645.5 | B by 181,832.5 · D by 211,208.5 · E by 251,041.5 · Control by 2,577,729 |
| test | 3.15.3 | Q/rain-gauge-map/592217 | 6,592,896 | B by 411,625 · D by 148,146 · E by 576,562.5 · Control by 1,984,938 |
| test | 3.15.3 | Q/rain-gauge-map/862117 | 6,063,167 | E by 354,479 · Control by 1,204,063 |
| test | 3.15.3 | R/handbook-localization/592217 | 8,504,771 | B by 425,104.5 · E by 17,541.5 · Control by 6,066,917 |
| test | 3.15.3 | R/handbook-localization/862117 | 7,432,646 | B by 6,666.5 · E by 197,146 · Control by 5,082,146.5 |
| test | 3.15.3 | S/stencil-contact-sheet/592217 | 8,725,292 | A by 110,875.5 · B by 151,000 · E by 438,979.5 · Control by 4,766,667 |
| test | 3.15.3 | S/stencil-contact-sheet/862117 | 8,456,437 | E by 20,832.5 · Control by 4,352,312 |
| project | 3.13.18 | H/source-review-pane/1 | 7,479,020.5 | Masked by 87,145.5 · A by 192,103.5 · B by 365,458 · E by 204,895.5 · Control by 5,763,708 |
| project | 3.15.3 | H/source-review-pane/1 | 7,101,041.5 | Masked by 66,229 · A by 123,708.5 · B by 348,624.5 · E by 224,000 · Control by 5,616,000 |
| sealed | 3.13.18 | one/guide-localization/137359 | 2,951,125 | B by 242,833.5 · E by 151,416.5 · Control by 916,708.5 |
| sealed | 3.13.18 | one/guide-localization/752993 | 2,593,917 | B by 222,167 · E by 80,480 · Control by 757,917 |
| sealed | 3.13.18 | three/meter-reconciliation/137359 | 2,098,750 | E by 99,375 |
| sealed | 3.13.18 | three/meter-reconciliation/752993 | 2,196,666 | E by 81,145 |
| sealed | 3.13.18 | two/delivery-quotes/137359 | 12,136,208.5 | Masked by 209,958.5 · A by 203,333.5 · B by 830,416.5 · D by 189,708.5 · E by 110,187.5 · Control by 7,674,208.5 |
| sealed | 3.13.18 | two/delivery-quotes/752993 | 12,194,083 | A by 204,166.5 · B by 825,333 · E by 128,021 · Control by 7,837,687 |
| sealed | 3.15.3 | one/guide-localization/137359 | 2,868,125 | Masked by 71,396 · A by 81,146 · B by 346,187.5 · D by 88,208.5 · E by 257,645.5 · Control by 987,958 |
| sealed | 3.15.3 | one/guide-localization/752993 | 2,625,749.5 | Masked by 232,124.5 · A by 261,624 · B by 435,250 · D by 72,083 · E by 258,479 · Control by 889,041 |
| sealed | 3.15.3 | three/meter-reconciliation/137359 | 2,274,166.5 | B by 152,437 · E by 284,187.5 · Control by 109,396 |
| sealed | 3.15.3 | three/meter-reconciliation/752993 | 2,365,146 | B by 144,042 · E by 307,417 · Control by 124,271 |
| sealed | 3.15.3 | two/delivery-quotes/137359 | 12,164,458 | Masked by 562,104 · A by 426,082.5 · B by 1,216,083 · D by 432,041.5 · E by 590,478.5 · Control by 8,523,021 |
| sealed | 3.15.3 | two/delivery-quotes/752993 | 11,902,583.5 | Masked by 270,416.5 · A by 342,812.5 · B by 998,042 · D by 269,479.5 · E by 552,562.5 · Control by 8,302,563 |
| development | 3.13.18 | new/I/content-rebuild/367183 | 659,042 | Masked by 33,438 · A by 28,521 · D by 24,041.5 · E by 30,458.5 · Control by 348,604.5 |
| development | 3.13.18 | new/I/content-rebuild/706213 | 651,000 | Masked by 12,854 · A by 4,437 · E by 12,353.5 · Control by 327,333 |
| development | 3.13.18 | new/J/morning-train-connections/367183 | 3,910,645.5 | Masked by 382,520.5 · A by 300,416.5 · B by 318,062.5 · D by 326,020 · E by 106,666 · Control by 2,204,333 |
| development | 3.13.18 | new/J/morning-train-connections/706213 | 3,910,354 | Masked by 320,021 · A by 297,625 · B by 251,854.5 · D by 260,979 · E by 126,479 · Control by 2,154,749.5 |
| development | 3.13.18 | new/K/tote-dispatch/367183 | 1,426,187.5 | Masked by 102,604 · A by 55,666.5 · B by 21,229 · D by 43,479.5 · E by 7,812.5 · Control by 1,225,979 |
| development | 3.13.18 | new/K/tote-dispatch/706213 | 1,594,479.5 | Masked by 105,812.5 · A by 69,792.5 · B by 38,104.5 · D by 79,604.5 · E by 40,708.5 · Control by 1,403,937.5 |
| development | 3.13.18 | new/L/catalogue-line-preview/367183 | 1,246,312.5 | Masked by 43,458.5 · A by 36,792 · B by 19,187.5 · D by 39,896 · E by 25,437.5 · Control by 277,104.5 |
| development | 3.13.18 | new/L/catalogue-line-preview/706213 | 1,156,145.5 | Masked by 24,895 · D by 7,958 · Control by 215,125 |
| development | 3.13.18 | new/M/factory-availability/367183 | 697,042 | B by 9,375.5 · E by 27,980 · Control by 308,979.5 |
| development | 3.13.18 | new/M/factory-availability/706213 | 677,313 | B by 22,542 · E by 37,750 · Control by 324,354.5 |
| development | 3.13.18 | new/N/corridor-comparison/367183 | 3,146,958 | B by 95,874.5 · E by 15,041.5 · Control by 1,923,875 |
| development | 3.13.18 | new/N/corridor-comparison/706213 | 3,176,229 | Masked by 6,333 · B by 88,875 · E by 41,854 · Control by 1,967,166.5 |
| development | 3.13.18 | new/O/automatic-playlist/367183 | 5,472,667 | A by 28,792 · D by 38,563 · E by 104,000 · Control by 4,069,792 |
| development | 3.13.18 | new/O/automatic-playlist/706213 | 5,587,249.5 | Masked by 137,166.5 · A by 167,061.5 · B by 58,874.5 · D by 91,291 · E by 163,166.5 · Control by 4,194,208 |
| development | 3.13.18 | new/P/checkout-visibility/367183 | 172,437.5 | B by 5,791.5 · E by 5,896 · Control by 58,562 |
| development | 3.13.18 | new/P/checkout-visibility/706213 | 163,708.5 | B by 3,542 · E by 7,916.5 · Control by 43,750 |
| development | 3.13.18 | new/Q/rack-temperatures/367183 | 5,521,354 | NativeDirect by 545,728.5 · B by 184,645.5 · D by 62,895.5 · E by 113,708 · Control by 3,741,666.5 |
| development | 3.13.18 | new/Q/rack-temperatures/706213 | 6,268,479 | NativeDirect by 1,225,958.5 · Masked by 467,458.5 · A by 437,188 · B by 895,396 · D by 436,771 · E by 750,437.5 · Control by 4,453,979 |
| development | 3.13.18 | new/R/gallery-translation-board/367183 | 1,447,603.5 | Masked by 12,874.5 · A by 33,520 · B by 48,186.5 · E by 65,791 · Control by 684,707.5 |
| development | 3.13.18 | new/R/gallery-translation-board/706213 | 1,470,083.5 | B by 20,833.5 · E by 26,750 · Control by 695,583.5 |
| development | 3.13.18 | new/S/icon-preview-edits/367183 | 9,998,437.5 | Masked by 380,374.5 · A by 456,270.5 · B by 269,500 · D by 323,646 · E by 27,979 · Control by 9,340,458.5 |
| development | 3.13.18 | new/S/icon-preview-edits/706213 | 10,155,791.5 | Masked by 376,624.5 · A by 728,895.5 · B by 429,021 · D by 294,125 · E by 160,833.5 · Control by 9,491,833.5 |
| development | 3.13.18 | previous/N/bottling-orders/613939 | 5,891,187.5 | NativeDirect by 869,958 · Masked by 317,021 · A by 91,375 · B by 334,104.5 · D by 289,458.5 · E by 92,770.5 |
| development | 3.13.18 | previous/N/bottling-orders/928817 | 5,627,104.5 | NativeDirect by 636,459 · Masked by 190,687.5 · A by 119,021 · B by 271,250 · D by 180,833.5 · E by 147,479.5 |
| development | 3.13.18 | previous/N/kitchen-quotes/613939 | 813,270.5 | E by 42,812 |
| development | 3.13.18 | previous/N/kitchen-quotes/928817 | 851,500 | E by 41,354 |
| development | 3.13.18 | previous/O/cafe-menu/613939 | 606,875 | Masked by 7,208 · A by 14,729.5 · B by 4,250 · D by 11,104.5 · E by 19,624.5 |
| development | 3.13.18 | previous/O/cafe-menu/928817 | 601,333.5 | Masked by 26,229 · A by 11,875.5 · B by 11,729 · D by 14,750 · E by 14,520.5 |
| development | 3.13.18 | previous/O/rail-preview/613939 | 7,070,958.5 | NativeDirect by 413,000 · Masked by 205,375 · A by 163,479.5 · B by 215,750 · D by 150,687 |
| development | 3.13.18 | previous/O/rail-preview/928817 | 7,221,416.5 | NativeDirect by 345,208.5 · Masked by 252,624.5 · A by 316,145.5 · B by 233,229 · D by 92,979.5 |
| development | 3.13.18 | previous/P/canvas-extent/613939 | 840,521 | Masked by 3,479.5 · B by 7,688 · E by 11,042 |
| development | 3.13.18 | previous/P/canvas-extent/928817 | 812,917 | Masked by 5,958.5 · A by 771 · B by 7,813 · E by 13,792 |
| development | 3.13.18 | previous/P/inspector-reflow/613939 | 7,467,354 | Masked by 608,312 · A by 451,896 · B by 403,396 · D by 591,291.5 · E by 199,937.5 |
| development | 3.13.18 | previous/P/inspector-reflow/928817 | 7,494,416.5 | Masked by 376,146 · A by 321,749.5 · B by 235,521 · D by 300,083 |
| development | 3.13.18 | previous/Q/airport-arrivals/613939 | 3,239,708 | Masked by 73,083 · A by 66,792 · D by 106,062 · E by 85,375 |
| development | 3.13.18 | previous/Q/airport-arrivals/928817 | 2,814,979.5 | A by 24,395.5 · D by 25,688 · E by 44,375 |
| development | 3.13.18 | previous/Q/evening-deadlines/613939 | 20,619,229.5 | NativeDirect by 1,428,375.5 · Masked by 1,606,396 · A by 1,365,354 · B by 151,833.5 · D by 1,862,313 · E by 287,021 |
| development | 3.13.18 | previous/Q/evening-deadlines/928817 | 20,015,437 | NativeDirect by 1,125,353.5 · Masked by 1,701,312 · A by 1,869,957.5 · B by 1,106,582.5 · D by 1,824,375 · E by 283,624.5 |
| development | 3.13.18 | previous/R/listing-import-checks/613939 | 14,320,187.5 | NativeDirect by 808,875 |
| development | 3.13.18 | previous/R/listing-import-checks/928817 | 14,509,666.5 | NativeDirect by 1,009,937.5 · Masked by 226,500 · A by 73,458.5 · B by 288,146 · E by 272,895.5 |
| development | 3.13.18 | previous/R/member-delivery-checks/613939 | 407,979 | E by 21,312 |
| development | 3.13.18 | previous/R/member-delivery-checks/928817 | 406,624.5 | E by 15,708 |
| development | 3.13.18 | previous/S/desk-assembly-quotes/613939 | 2,182,604.5 | Masked by 116,146 · A by 96,000 · B by 91,250.5 · D by 112,791.5 · E by 4,980 |
| development | 3.13.18 | previous/S/desk-assembly-quotes/928817 | 2,337,396 | Masked by 150,500.5 · A by 101,479 · B by 75,750 · D by 138,792 · E by 42,562.5 |
| development | 3.13.18 | previous/S/garment-shift-plans/613939 | 7,215,500 | NativeDirect by 1,039,645.5 · Masked by 669,354.5 · A by 628,479 · B by 561,896 · D by 544,750 |
| development | 3.13.18 | previous/S/garment-shift-plans/928817 | 7,259,729 | NativeDirect by 1,132,687.5 · Masked by 714,000 · A by 715,020.5 · B by 619,625 · D by 678,604 · E by 270,312.5 |
| development | 3.13.18 | project/project/project-release/613939 | 928,771 | Masked by 51,041.5 · A by 38,250.5 · B by 21,104.5 · D by 39,166.5 · E by 31,730 · Control by 457,375 |
| development | 3.13.18 | project/project/project-release/928817 | 1,014,854.5 | A by 11,917 · B by 9,312.5 · Control by 479,417 |
| development | 3.13.18 | project/project/project-review/613939 | 11,033,125.5 | Masked by 207,480 · A by 258,438 · B by 251,938 · D by 108,354.5 · E by 154,583.5 · Control by 8,890,667 |
| development | 3.13.18 | project/project/project-review/928817 | 11,945,083.5 | Masked by 858,729.5 · B by 157,791.5 · D by 791,791.5 · Control by 9,700,063 |
| development | 3.15.3 | new/I/content-rebuild/367183 | 626,771 | Masked by 271 · A by 12,104.5 · E by 13,958 · Control by 365,333.5 |
| development | 3.15.3 | new/I/content-rebuild/706213 | 615,354.5 | Masked by 10,792 · Control by 388,042.5 |
| development | 3.15.3 | new/J/morning-train-connections/367183 | 3,831,563 | Masked by 488,854.5 · A by 407,438 · B by 400,542 · D by 449,708.5 · E by 189,084 · Control by 2,222,709 |
| development | 3.15.3 | new/J/morning-train-connections/706213 | 3,619,417 | Masked by 372,417 · A by 273,667 · B by 335,438 · D by 314,083.5 · E by 59,125.5 · Control by 2,055,771 |
| development | 3.15.3 | new/K/tote-dispatch/367183 | 1,335,312.5 | Masked by 69,875 · A by 44,187.5 · B by 25,770.5 · D by 64,562.5 · E by 10,271 · Control by 1,167,750 |
| development | 3.15.3 | new/K/tote-dispatch/706213 | 1,499,771 | Masked by 75,021 · A by 41,438 · B by 13,729.5 · D by 42,792 · E by 4,208.5 · Control by 1,323,458.5 |
| development | 3.15.3 | new/L/catalogue-line-preview/367183 | 1,017,625 | Masked by 45,208 · A by 34,958.5 · B by 12,833 · D by 12,687.5 · E by 24,791.5 · Control by 119,041.5 |
| development | 3.15.3 | new/L/catalogue-line-preview/706213 | 971,354 | Masked by 19,333 · A by 31,000 · B by 18,916 · D by 21,604 · E by 4,728.5 · Control by 115,416.5 |
| development | 3.15.3 | new/M/factory-availability/367183 | 563,542 | E by 16,646 · Control by 294,146.5 |
| development | 3.15.3 | new/M/factory-availability/706213 | 551,896 | E by 21,396 · Control by 282,708.5 |
| development | 3.15.3 | new/N/corridor-comparison/367183 | 2,761,521 | B by 1,313 · E by 17,812.5 · Control by 1,669,458.5 |
| development | 3.15.3 | new/N/corridor-comparison/706213 | 3,995,708.5 | NativeDirect by 738,521 · A by 873,979.5 · D by 129,541.5 · E by 361,166.5 · Control by 2,635,188 |
| development | 3.15.3 | new/O/automatic-playlist/367183 | 4,559,916.5 | Masked by 179,354 · A by 103,146 · B by 71,000 · D by 150,374.5 · E by 197,521 · Control by 3,387,187.5 |
| development | 3.15.3 | new/O/automatic-playlist/706213 | 4,623,562.5 | Masked by 83,229 · A by 2,229 · E by 11,187.5 · Control by 3,439,187.5 |
| development | 3.15.3 | new/P/checkout-visibility/367183 | 130,000.5 | B by 1,792.5 · E by 4,563 · Control by 24,479.5 |
| development | 3.15.3 | new/P/checkout-visibility/706213 | 124,791.5 | B by 3,583 · E by 6,021 · Control by 19,271 |
| development | 3.15.3 | new/Q/rack-temperatures/367183 | 5,120,812 | NativeDirect by 665,833 · Masked by 56,353.5 · B by 263,645.5 · E by 104,437 · Control by 3,547,687 |
| development | 3.15.3 | new/Q/rack-temperatures/706213 | 5,161,104.5 | NativeDirect by 664,125 · Masked by 96,062.5 · B by 103,729.5 · E by 71,500.5 · Control by 3,581,438 |
| development | 3.15.3 | new/R/gallery-translation-board/367183 | 1,399,417 | B by 43,792 · E by 33,604.5 · Control by 706,730 |
| development | 3.15.3 | new/R/gallery-translation-board/706213 | 1,442,875 | Masked by 32,645.5 · A by 35,604 · B by 66,916.5 · D by 7,916.5 · E by 72,916.5 · Control by 759,249.5 |
| development | 3.15.3 | new/S/icon-preview-edits/367183 | 8,230,438 | Masked by 692,083.5 · A by 658,563 · B by 434,209 · D by 503,542 · E by 167,063 · Control by 7,668,479.5 |
| development | 3.15.3 | new/S/icon-preview-edits/706213 | 8,026,708.5 | Masked by 582,646 · A by 438,500.5 · B by 312,563 · D by 441,854 · E by 97,729 · Control by 7,464,562 |
| development | 3.15.3 | previous/N/bottling-orders/613939 | 5,732,792 | NativeDirect by 619,292 · Masked by 164,896 · A by 100,105 · B by 198,792 · D by 81,417 · E by 65,854 |
| development | 3.15.3 | previous/N/bottling-orders/928817 | 5,711,458.5 | NativeDirect by 591,375 · Masked by 161,271 · A by 83,083 · B by 187,959 · D by 63,646 · E by 31,000 |
| development | 3.15.3 | previous/N/kitchen-quotes/613939 | 682,250.5 | E by 15,646.5 |
| development | 3.15.3 | previous/N/kitchen-quotes/928817 | 676,041.5 | E by 21,833 |
| development | 3.15.3 | previous/O/cafe-menu/613939 | 556,229.5 | Masked by 27,562.5 · A by 13,854.5 · B by 4,479.5 · D by 11,375.5 · E by 12,729.5 |
| development | 3.15.3 | previous/O/cafe-menu/928817 | 520,125 | Masked by 10,000 · A by 15,854 · B by 6,541.5 · D by 7,770.5 · E by 16,020.5 |
| development | 3.15.3 | previous/O/rail-preview/613939 | 6,354,542 | NativeDirect by 265,979.5 · Masked by 159,834 · B by 68,625 · D by 198,042 · E by 147,229.5 |
| development | 3.15.3 | previous/O/rail-preview/928817 | 6,453,458.5 | NativeDirect by 650,125 · Masked by 345,812.5 · A by 331,187.5 · B by 377,896 · D by 425,500 · E by 267,834 |
| development | 3.15.3 | previous/P/canvas-extent/613939 | 689,562.5 | B by 8,625 · E by 11,979 |
| development | 3.15.3 | previous/P/canvas-extent/928817 | 756,020.5 | Masked by 2,312 · A by 1,541 · B by 7,729 · E by 26,249.5 |
| development | 3.15.3 | previous/P/inspector-reflow/613939 | 6,773,542 | Masked by 498,187.5 · A by 371,937.5 · B by 10,521.5 · D by 408,562.5 · E by 47,520.5 |
| development | 3.15.3 | previous/P/inspector-reflow/928817 | 7,422,083 | Masked by 581,000 · A by 532,499.5 · B by 440,145.5 · D by 375,062 · E by 139,291.5 |
| development | 3.15.3 | previous/Q/airport-arrivals/613939 | 2,353,291.5 | Masked by 67,000 · A by 66,250 · D by 91,083 · E by 44,312 |
| development | 3.15.3 | previous/Q/airport-arrivals/928817 | 2,207,229.5 | Masked by 97,375 · A by 68,958.5 · D by 103,854.5 · E by 48,437.5 |
| development | 3.15.3 | previous/Q/evening-deadlines/613939 | 15,100,396 | NativeDirect by 1,526,396 · Masked by 1,624,459 · A by 1,791,167 · B by 1,029,979.5 · D by 1,724,687.5 · E by 259,042 |
| development | 3.15.3 | previous/Q/evening-deadlines/928817 | 15,300,604.5 | NativeDirect by 1,632,083.5 · Masked by 1,518,417 · A by 1,936,771.5 · B by 1,289,792.5 · D by 1,802,042.5 · E by 247,062.5 |
| development | 3.15.3 | previous/R/listing-import-checks/613939 | 12,353,645.5 | NativeDirect by 750,249.5 · B by 233,978.5 · E by 80,625 |
| development | 3.15.3 | previous/R/listing-import-checks/928817 | 12,305,083.5 | NativeDirect by 787,083 · B by 223,042 · E by 225,687.5 |
| development | 3.15.3 | previous/R/member-delivery-checks/613939 | 344,895.5 | E by 15,270.5 |
| development | 3.15.3 | previous/R/member-delivery-checks/928817 | 375,146 | B by 16,958.5 · E by 24,542 |
| development | 3.15.3 | previous/S/desk-assembly-quotes/613939 | 2,030,416.5 | Masked by 106,374.5 · A by 56,208 · B by 56,166.5 · D by 45,667 · E by 30,375.5 |
| development | 3.15.3 | previous/S/desk-assembly-quotes/928817 | 2,014,416 | Masked by 108,832.5 · A by 104,312 · B by 38,207.5 · D by 97,249 · E by 2,916 |
| development | 3.15.3 | previous/S/garment-shift-plans/613939 | 5,930,979 | NativeDirect by 1,010,708 · Masked by 582,166.5 · A by 523,291.5 · B by 311,396 · D by 457,853.5 · E by 89,687 |
| development | 3.15.3 | previous/S/garment-shift-plans/928817 | 5,840,167 | NativeDirect by 972,750 · Masked by 465,271 · A by 518,813 · B by 315,125.5 · D by 250,500 |
| development | 3.15.3 | project/project/project-release/613939 | 904,000 | Masked by 22,000.5 · A by 33,041.5 · D by 3,916.5 · E by 9,458.5 · Control by 467,875 |
| development | 3.15.3 | project/project/project-release/928817 | 936,812.5 | Masked by 18,916.5 · A by 19,084 · D by 14,395.5 · E by 7,375.5 · Control by 466,354.5 |
| development | 3.15.3 | project/project/project-review/613939 | 11,430,104.5 | Masked by 179,125.5 · A by 176,938 · D by 183,708.5 · Control by 9,446,521 |
| development | 3.15.3 | project/project/project-review/928817 | 11,316,833.5 | Masked by 592,688 · A by 507,771 · B by 175,083.5 · D by 422,041.5 · E by 233,333.5 · Control by 9,370,562.5 |

## Calculation calls outside timing

Counts include nested calculations and agree across runtimes. Hybrid must match E in ordered calls per frame when collecting or replaying. Control can do its own work without invoking the supplied function. Counts alone do not predict elapsed time.

| Group | NativeDirect | Masked | A | B | D | E | Hybrid | Control |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| test | 951,489 | 526,260 | 496,256 | 457,816 | 526,260 | 457,816 | 457,816 | 0 |
| project | 51,417 | 25,064 | 24,726 | 24,105 | 25,064 | 24,105 | 24,105 | 0 |
| sealed | 198,505 | 115,067 | 109,913 | 94,377 | 115,067 | 94,377 | 94,377 | 0 |
| development | 1,113,145 | 552,935 | 552,935 | 552,935 | 552,935 | 552,935 | 552,935 | 342,138 |

## Per-stream medians in nanoseconds

| Group | CPython | Stream | NativeDirect | Masked | A | B | D | E | Hybrid | Control |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| test | 3.13.18 | I/print-manual/592217 | 11,041,729.5 | 7,241,916.5 | 6,354,146 | 4,163,771 | 7,297,563 | 4,229,604 | 4,425,042 | 2,596,833 |
| test | 3.13.18 | I/print-manual/862117 | 12,626,271 | 8,489,500 | 7,190,458.5 | 4,889,958.5 | 8,477,687.5 | 5,051,333 | 5,153,729 | 2,972,208.5 |
| test | 3.13.18 | J/asset-build-plan/592217 | 11,136,604 | 7,089,958.5 | 5,645,500 | 5,297,500 | 6,695,645.5 | 5,182,375 | 5,300,396 | 3,974,708.5 |
| test | 3.13.18 | J/asset-build-plan/862117 | 11,202,604.5 | 7,252,937.5 | 5,454,541.5 | 5,262,312.5 | 6,661,354 | 5,255,020.5 | 5,508,063 | 3,944,188 |
| test | 3.13.18 | K/supplier-quotes/592217 | 9,193,271 | 7,011,312.5 | 6,781,625.5 | 6,973,896 | 7,076,125 | 6,694,374.5 | 7,060,729.5 | 3,736,708 |
| test | 3.13.18 | K/supplier-quotes/862117 | 8,788,875 | 6,620,479 | 6,366,188 | 6,510,562 | 6,641,208 | 6,265,771 | 6,595,666.5 | 3,527,812.5 |
| test | 3.13.18 | L/bike-dock-heatmap/592217 | 14,764,396 | 14,182,333.5 | 14,143,541.5 | 13,804,854 | 13,590,375 | 13,886,458 | 14,296,354 | 9,208,208.5 |
| test | 3.13.18 | L/bike-dock-heatmap/862117 | 14,224,354 | 13,662,146 | 13,790,417 | 13,791,729 | 13,597,478.5 | 13,669,250 | 13,987,125 | 8,350,333.5 |
| test | 3.13.18 | M/arrangement-preview/592217 | 13,121,104 | 9,812,062.5 | 9,565,270.5 | 7,625,000 | 10,083,666.5 | 7,631,375 | 7,702,666.5 | 3,726,145.5 |
| test | 3.13.18 | M/arrangement-preview/862117 | 13,754,104 | 10,662,458.5 | 10,402,125 | 8,218,958 | 10,486,416.5 | 7,986,979.5 | 8,388,667 | 3,931,812.5 |
| test | 3.13.18 | N/room-search/592217 | 24,413,417 | 17,513,917 | 17,455,646 | 17,220,895.5 | 17,621,375 | 17,286,521 | 17,461,229 | 2,474,812.5 |
| test | 3.13.18 | N/room-search/862117 | 25,486,625 | 19,020,750 | 17,803,250 | 18,298,271 | 20,002,291.5 | 19,497,208.5 | 18,255,917 | 2,480,729.5 |
| test | 3.13.18 | O/kit-availability/592217 | 13,643,938 | 7,624,771 | 7,270,333.5 | 5,087,312.5 | 7,176,937.5 | 5,264,437.5 | 5,903,083.5 | 2,412,166.5 |
| test | 3.13.18 | O/kit-availability/862117 | 13,110,042 | 6,867,250 | 6,155,167 | 4,951,875 | 6,869,625 | 5,034,812.5 | 5,227,250 | 2,225,333.5 |
| test | 3.13.18 | P/transit-board/592217 | 7,584,771 | 4,568,938 | 4,592,917 | 4,587,562.5 | 4,630,395.5 | 4,553,750 | 4,741,000.5 | 2,393,604 |
| test | 3.13.18 | P/transit-board/862117 | 7,394,249.5 | 4,387,541 | 4,589,937 | 4,541,812.5 | 4,433,666 | 4,362,479 | 4,527,458.5 | 2,303,187.5 |
| test | 3.13.18 | Q/rain-gauge-map/592217 | 7,981,062.5 | 5,890,146 | 5,555,229 | 5,210,146 | 6,038,833.5 | 5,152,917 | 5,503,874.5 | 4,400,666.5 |
| test | 3.13.18 | Q/rain-gauge-map/862117 | 8,122,521 | 5,912,875.5 | 5,566,541.5 | 5,218,083.5 | 5,920,145.5 | 5,328,437 | 5,580,437.5 | 4,311,125.5 |
| test | 3.13.18 | R/handbook-localization/592217 | 36,064,312.5 | 13,591,146 | 13,847,896 | 10,512,854 | 15,131,041.5 | 11,132,187.5 | 9,073,729 | 3,377,062.5 |
| test | 3.13.18 | R/handbook-localization/862117 | 37,829,833.5 | 14,346,291.5 | 12,433,354 | 9,794,333 | 12,766,396 | 9,379,625 | 9,032,771.5 | 3,012,958.5 |
| test | 3.13.18 | S/stencil-contact-sheet/592217 | 20,073,854.5 | 11,151,354 | 10,663,646 | 11,302,479 | 12,773,937 | 10,939,271 | 11,054,083.5 | 5,396,729.5 |
| test | 3.13.18 | S/stencil-contact-sheet/862117 | 17,425,562.5 | 9,954,375 | 9,912,042 | 9,881,895.5 | 10,332,291.5 | 9,865,062.5 | 9,936,458 | 4,348,479 |
| test | 3.15.3 | I/print-manual/592217 | 12,658,854 | 9,430,937.5 | 7,610,187.5 | 5,247,583.5 | 8,339,187.5 | 4,754,041.5 | 5,662,646 | 3,012,062.5 |
| test | 3.15.3 | I/print-manual/862117 | 11,966,249.5 | 8,131,229 | 6,914,792 | 4,682,312.5 | 7,997,604 | 4,695,604 | 4,890,625.5 | 2,828,187.5 |
| test | 3.15.3 | J/asset-build-plan/592217 | 9,362,708.5 | 5,981,562.5 | 5,086,604 | 4,489,083.5 | 6,148,021 | 4,376,791.5 | 4,563,791.5 | 3,405,313 |
| test | 3.15.3 | J/asset-build-plan/862117 | 9,418,292 | 5,994,937.5 | 5,036,375.5 | 4,722,999.5 | 6,041,937.5 | 4,890,958.5 | 5,133,813 | 3,716,354.5 |
| test | 3.15.3 | K/supplier-quotes/592217 | 12,048,188 | 8,160,208.5 | 8,019,437.5 | 8,315,291.5 | 10,883,083.5 | 9,455,250 | 8,814,833.5 | 3,478,083.5 |
| test | 3.15.3 | K/supplier-quotes/862117 | 8,229,875 | 6,032,542 | 5,854,437.5 | 5,947,520.5 | 6,160,958.5 | 5,775,458.5 | 5,980,104 | 2,972,063 |
| test | 3.15.3 | L/bike-dock-heatmap/592217 | 14,914,167 | 13,631,979.5 | 14,226,875 | 13,365,791.5 | 13,603,312.5 | 13,756,749.5 | 14,008,979 | 8,655,500.5 |
| test | 3.15.3 | L/bike-dock-heatmap/862117 | 13,874,874.5 | 14,203,687.5 | 13,900,291 | 14,028,521 | 14,300,958 | 13,755,333 | 14,022,416.5 | 8,532,312.5 |
| test | 3.15.3 | M/arrangement-preview/592217 | 15,258,479 | 12,513,771 | 11,996,292 | 9,919,438 | 12,648,375 | 8,935,958 | 8,689,624.5 | 4,244,479 |
| test | 3.15.3 | M/arrangement-preview/862117 | 14,002,416.5 | 10,889,417 | 10,697,958.5 | 8,321,854.5 | 10,860,999.5 | 8,192,500 | 8,626,688 | 3,864,875 |
| test | 3.15.3 | N/room-search/592217 | 22,580,208 | 16,938,374.5 | 16,413,750 | 15,820,458 | 16,616,979 | 16,123,125 | 16,851,229 | 2,049,062.5 |
| test | 3.15.3 | N/room-search/862117 | 22,670,354.5 | 16,829,854 | 16,236,792 | 16,202,333.5 | 17,160,312.5 | 16,146,312.5 | 16,530,333 | 2,090,375 |
| test | 3.15.3 | O/kit-availability/592217 | 12,759,833 | 7,121,187.5 | 6,602,875 | 4,906,708.5 | 7,184,167 | 4,965,999.5 | 5,496,000 | 2,061,292 |
| test | 3.15.3 | O/kit-availability/862117 | 11,419,271 | 6,277,249.5 | 5,784,291.5 | 4,472,291.5 | 6,439,312.5 | 4,407,666.5 | 4,841,229 | 1,827,229.5 |
| test | 3.15.3 | P/transit-board/592217 | 7,867,729.5 | 4,678,625 | 4,580,770.5 | 4,469,645.5 | 4,203,437 | 4,230,687.5 | 4,574,708.5 | 1,790,604 |
| test | 3.15.3 | P/transit-board/862117 | 7,072,125 | 4,389,833.5 | 4,361,229.5 | 4,169,813 | 4,140,437 | 4,100,604 | 4,351,645.5 | 1,773,916.5 |
| test | 3.15.3 | Q/rain-gauge-map/592217 | 8,298,375.5 | 7,027,667 | 6,977,062.5 | 6,181,271 | 6,444,750 | 6,016,333.5 | 6,592,896 | 4,607,958 |
| test | 3.15.3 | Q/rain-gauge-map/862117 | 9,005,500 | 9,374,541.5 | 7,826,292 | 7,491,292 | 8,031,062.5 | 5,708,688 | 6,063,167 | 4,859,104 |
| test | 3.15.3 | R/handbook-localization/592217 | 30,637,708.5 | 11,133,395.5 | 10,769,166.5 | 8,079,666.5 | 11,097,500 | 8,487,229.5 | 8,504,771 | 2,437,854 |
| test | 3.15.3 | R/handbook-localization/862117 | 27,953,895.5 | 10,654,645.5 | 9,838,145.5 | 7,425,979.5 | 10,713,041.5 | 7,235,500 | 7,432,646 | 2,350,499.5 |
| test | 3.15.3 | S/stencil-contact-sheet/592217 | 15,933,770.5 | 9,122,208.5 | 8,614,416.5 | 8,574,292 | 9,198,750.5 | 8,286,312.5 | 8,725,292 | 3,958,625 |
| test | 3.15.3 | S/stencil-contact-sheet/862117 | 16,087,271.5 | 9,006,875 | 8,740,604.5 | 8,463,854.5 | 9,122,208 | 8,435,604.5 | 8,456,437 | 4,104,125 |
| project | 3.13.18 | H/source-review-pane/1 | 12,864,688 | 7,391,875 | 7,286,917 | 7,113,562.5 | 7,522,625 | 7,274,125 | 7,479,020.5 | 1,715,312.5 |
| project | 3.15.3 | H/source-review-pane/1 | 12,249,042 | 7,034,812.5 | 6,977,333 | 6,752,417 | 7,257,354.5 | 6,877,041.5 | 7,101,041.5 | 1,485,041.5 |
| sealed | 3.13.18 | one/guide-localization/137359 | 4,014,729.5 | 3,002,292 | 2,984,333.5 | 2,708,291.5 | 3,026,854.5 | 2,799,708.5 | 2,951,125 | 2,034,416.5 |
| sealed | 3.13.18 | one/guide-localization/752993 | 3,922,395.5 | 2,681,271 | 2,708,771 | 2,371,750 | 2,647,583.5 | 2,513,437 | 2,593,917 | 1,836,000 |
| sealed | 3.13.18 | three/meter-reconciliation/137359 | 4,809,812.5 | 3,487,146.5 | 3,131,500 | 2,106,792 | 3,537,354 | 1,999,375 | 2,098,750 | 2,522,187.5 |
| sealed | 3.13.18 | three/meter-reconciliation/752993 | 5,150,333.5 | 3,693,313 | 3,448,812.5 | 2,261,312.5 | 3,782,333.5 | 2,115,521 | 2,196,666 | 2,629,792 |
| sealed | 3.13.18 | two/delivery-quotes/137359 | 15,897,188 | 11,926,250 | 11,932,875 | 11,305,792 | 11,946,500 | 12,026,021 | 12,136,208.5 | 4,462,000 |
| sealed | 3.13.18 | two/delivery-quotes/752993 | 15,866,416.5 | 12,478,250 | 11,989,916.5 | 11,368,750 | 12,385,250 | 12,066,062 | 12,194,083 | 4,356,396 |
| sealed | 3.15.3 | one/guide-localization/137359 | 3,630,353.5 | 2,796,729 | 2,786,979 | 2,521,937.5 | 2,779,916.5 | 2,610,479.5 | 2,868,125 | 1,880,167 |
| sealed | 3.15.3 | one/guide-localization/752993 | 3,517,771 | 2,393,625 | 2,364,125.5 | 2,190,499.5 | 2,553,666.5 | 2,367,270.5 | 2,625,749.5 | 1,736,708.5 |
| sealed | 3.15.3 | three/meter-reconciliation/137359 | 4,649,396 | 3,351,625 | 3,081,021 | 2,121,729.5 | 3,478,270.5 | 1,989,979 | 2,274,166.5 | 2,164,770.5 |
| sealed | 3.15.3 | three/meter-reconciliation/752993 | 4,920,021 | 3,525,312 | 3,263,042 | 2,221,104 | 3,630,500 | 2,057,729 | 2,365,146 | 2,240,875 |
| sealed | 3.15.3 | two/delivery-quotes/137359 | 15,484,645.5 | 11,602,354 | 11,738,375.5 | 10,948,375 | 11,732,416.5 | 11,573,979.5 | 12,164,458 | 3,641,437 |
| sealed | 3.15.3 | two/delivery-quotes/752993 | 15,135,771 | 11,632,167 | 11,559,771 | 10,904,541.5 | 11,633,104 | 11,350,021 | 11,902,583.5 | 3,600,020.5 |
| development | 3.13.18 | new/I/content-rebuild/367183 | 5,418,875 | 625,604 | 630,521 | 659,542 | 635,000.5 | 628,583.5 | 659,042 | 310,437.5 |
| development | 3.13.18 | new/I/content-rebuild/706213 | 5,361,875 | 638,146 | 646,563 | 679,166.5 | 651,354 | 638,646.5 | 651,000 | 323,667 |
| development | 3.13.18 | new/J/morning-train-connections/367183 | 5,592,833.5 | 3,528,125 | 3,610,229 | 3,592,583 | 3,584,625.5 | 3,803,979.5 | 3,910,645.5 | 1,706,312.5 |
| development | 3.13.18 | new/J/morning-train-connections/706213 | 5,455,479 | 3,590,333 | 3,612,729 | 3,658,499.5 | 3,649,375 | 3,783,875 | 3,910,354 | 1,755,604.5 |
| development | 3.13.18 | new/K/tote-dispatch/367183 | 2,227,917 | 1,323,583.5 | 1,370,521 | 1,404,958.5 | 1,382,708 | 1,418,375 | 1,426,187.5 | 200,208.5 |
| development | 3.13.18 | new/K/tote-dispatch/706213 | 2,293,604 | 1,488,667 | 1,524,687 | 1,556,375 | 1,514,875 | 1,553,771 | 1,594,479.5 | 190,542 |
| development | 3.13.18 | new/L/catalogue-line-preview/367183 | 4,706,729 | 1,202,854 | 1,209,520.5 | 1,227,125 | 1,206,416.5 | 1,220,875 | 1,246,312.5 | 969,208 |
| development | 3.13.18 | new/L/catalogue-line-preview/706213 | 4,565,979.5 | 1,131,250.5 | 1,173,312.5 | 1,168,271 | 1,148,187.5 | 1,166,333 | 1,156,145.5 | 941,020.5 |
| development | 3.13.18 | new/M/factory-availability/367183 | 2,759,125 | 715,625 | 700,271 | 687,666.5 | 744,604 | 669,062 | 697,042 | 388,062.5 |
| development | 3.13.18 | new/M/factory-availability/706213 | 2,666,750 | 680,833 | 693,541.5 | 654,771 | 683,895.5 | 639,563 | 677,313 | 352,958.5 |
| development | 3.13.18 | new/N/corridor-comparison/367183 | 3,432,583.5 | 3,177,749.5 | 3,216,875.5 | 3,051,083.5 | 3,218,875 | 3,131,916.5 | 3,146,958 | 1,223,083 |
| development | 3.13.18 | new/N/corridor-comparison/706213 | 3,403,624.5 | 3,169,896 | 3,210,167 | 3,087,354 | 3,200,875.5 | 3,134,375 | 3,176,229 | 1,209,062.5 |
| development | 3.13.18 | new/O/automatic-playlist/367183 | 7,877,083 | 5,523,958.5 | 5,443,875 | 5,479,229 | 5,434,104 | 5,368,667 | 5,472,667 | 1,402,875 |
| development | 3.13.18 | new/O/automatic-playlist/706213 | 7,872,229 | 5,450,083 | 5,420,188 | 5,528,375 | 5,495,958.5 | 5,424,083 | 5,587,249.5 | 1,393,041.5 |
| development | 3.13.18 | new/P/checkout-visibility/367183 | 973,729.5 | 174,604 | 178,146 | 166,646 | 177,437.5 | 166,541.5 | 172,437.5 | 113,875.5 |
| development | 3.13.18 | new/P/checkout-visibility/706213 | 964,188 | 169,083 | 170,229.5 | 160,166.5 | 173,229.5 | 155,792 | 163,708.5 | 119,958.5 |
| development | 3.13.18 | new/Q/rack-temperatures/367183 | 4,975,625.5 | 5,641,396 | 5,742,208.5 | 5,336,708.5 | 5,458,458.5 | 5,407,646 | 5,521,354 | 1,779,687.5 |
| development | 3.13.18 | new/Q/rack-temperatures/706213 | 5,042,520.5 | 5,801,020.5 | 5,831,291 | 5,373,083 | 5,831,708 | 5,518,041.5 | 6,268,479 | 1,814,500 |
| development | 3.13.18 | new/R/gallery-translation-board/367183 | 9,400,125 | 1,434,729 | 1,414,083.5 | 1,399,417 | 1,448,396 | 1,381,812.5 | 1,447,603.5 | 762,896 |
| development | 3.13.18 | new/R/gallery-translation-board/706213 | 9,716,500.5 | 1,492,521 | 1,498,333 | 1,449,250 | 1,485,916.5 | 1,443,333.5 | 1,470,083.5 | 774,500 |
| development | 3.13.18 | new/S/icon-preview-edits/367183 | 13,825,146 | 9,618,063 | 9,542,167 | 9,728,937.5 | 9,674,791.5 | 9,970,458.5 | 9,998,437.5 | 657,979 |
| development | 3.13.18 | new/S/icon-preview-edits/706213 | 13,995,958.5 | 9,779,167 | 9,426,896 | 9,726,770.5 | 9,861,666.5 | 9,994,958 | 10,155,791.5 | 663,958 |
| development | 3.13.18 | previous/N/bottling-orders/613939 | 5,021,229.5 | 5,574,166.5 | 5,799,812.5 | 5,557,083 | 5,601,729 | 5,798,417 | 5,891,187.5 | 19,159,166.5 |
| development | 3.13.18 | previous/N/bottling-orders/928817 | 4,990,645.5 | 5,436,417 | 5,508,083.5 | 5,355,854.5 | 5,446,271 | 5,479,625 | 5,627,104.5 | 18,472,062.5 |
| development | 3.13.18 | previous/N/kitchen-quotes/613939 | 7,926,708.5 | 845,416.5 | 860,979.5 | 884,541.5 | 854,521.5 | 770,458.5 | 813,270.5 | 5,560,812.5 |
| development | 3.13.18 | previous/N/kitchen-quotes/928817 | 8,017,104.5 | 871,999.5 | 868,667 | 896,666.5 | 877,541.5 | 810,146 | 851,500 | 5,934,896 |
| development | 3.13.18 | previous/O/cafe-menu/613939 | 3,457,041 | 599,667 | 592,145.5 | 602,625 | 595,770.5 | 587,250.5 | 606,875 | 3,642,083.5 |
| development | 3.13.18 | previous/O/cafe-menu/928817 | 3,416,812.5 | 575,104.5 | 589,458 | 589,604.5 | 586,583.5 | 586,813 | 601,333.5 | 3,608,083 |
| development | 3.13.18 | previous/O/rail-preview/613939 | 6,657,958.5 | 6,865,583.5 | 6,907,479 | 6,855,208.5 | 6,920,271.5 | 7,072,978.5 | 7,070,958.5 | 21,591,541.5 |
| development | 3.13.18 | previous/O/rail-preview/928817 | 6,876,208 | 6,968,792 | 6,905,271 | 6,988,187.5 | 7,128,437 | 7,259,083.5 | 7,221,416.5 | 21,744,791.5 |
| development | 3.13.18 | previous/P/canvas-extent/613939 | 8,261,916.5 | 837,041.5 | 848,500 | 832,833 | 848,667 | 829,479 | 840,521 | 10,877,708 |
| development | 3.13.18 | previous/P/canvas-extent/928817 | 7,986,667 | 806,958.5 | 812,146 | 805,104 | 827,083 | 799,125 | 812,917 | 10,380,479.5 |
| development | 3.13.18 | previous/P/inspector-reflow/613939 | 8,022,583 | 6,859,042 | 7,015,458 | 7,063,958 | 6,876,062.5 | 7,267,416.5 | 7,467,354 | 28,059,250 |
| development | 3.13.18 | previous/P/inspector-reflow/928817 | 8,043,437.5 | 7,118,270.5 | 7,172,667 | 7,258,895.5 | 7,194,333.5 | 7,654,229 | 7,494,416.5 | 28,407,812.5 |
| development | 3.13.18 | previous/Q/airport-arrivals/613939 | 12,461,687.5 | 3,166,625 | 3,172,916 | 3,295,771 | 3,133,646 | 3,154,333 | 3,239,708 | 12,806,937.5 |
| development | 3.13.18 | previous/Q/airport-arrivals/928817 | 11,163,291.5 | 2,820,583.5 | 2,790,584 | 2,971,270.5 | 2,789,291.5 | 2,770,604.5 | 2,814,979.5 | 11,228,562 |
| development | 3.13.18 | previous/Q/evening-deadlines/613939 | 19,190,854 | 19,012,833.5 | 19,253,875.5 | 20,467,396 | 18,756,916.5 | 20,332,208.5 | 20,619,229.5 | 53,816,729.5 |
| development | 3.13.18 | previous/Q/evening-deadlines/928817 | 18,890,083.5 | 18,314,125 | 18,145,479.5 | 18,908,854.5 | 18,191,062 | 19,731,812.5 | 20,015,437 | 52,452,229 |
| development | 3.13.18 | previous/R/listing-import-checks/613939 | 13,511,312.5 | 14,793,000 | 14,883,041.5 | 14,367,583.5 | 14,630,812.5 | 14,567,000 | 14,320,187.5 | 41,340,208.5 |
| development | 3.13.18 | previous/R/listing-import-checks/928817 | 13,499,729 | 14,283,166.5 | 14,436,208 | 14,221,520.5 | 14,553,229 | 14,236,771 | 14,509,666.5 | 41,377,083.5 |
| development | 3.13.18 | previous/R/member-delivery-checks/613939 | 6,608,396 | 434,063 | 447,395.5 | 412,583 | 436,500 | 386,667 | 407,979 | 2,462,625 |
| development | 3.13.18 | previous/R/member-delivery-checks/928817 | 6,979,666.5 | 444,354 | 450,146 | 421,500.5 | 445,645.5 | 390,916.5 | 406,624.5 | 2,592,437.5 |
| development | 3.13.18 | previous/S/desk-assembly-quotes/613939 | 5,864,250 | 2,066,458.5 | 2,086,604.5 | 2,091,354 | 2,069,813 | 2,177,624.5 | 2,182,604.5 | 18,708,604 |
| development | 3.13.18 | previous/S/desk-assembly-quotes/928817 | 6,235,167 | 2,186,895.5 | 2,235,917 | 2,261,646 | 2,198,604 | 2,294,833.5 | 2,337,396 | 18,850,542 |
| development | 3.13.18 | previous/S/garment-shift-plans/613939 | 6,175,854.5 | 6,546,145.5 | 6,587,021 | 6,653,604 | 6,670,750 | 7,490,520.5 | 7,215,500 | 26,167,833.5 |
| development | 3.13.18 | previous/S/garment-shift-plans/928817 | 6,127,041.5 | 6,545,729 | 6,544,708.5 | 6,640,104 | 6,581,125 | 6,989,416.5 | 7,259,729 | 26,068,854.5 |
| development | 3.13.18 | project/project/project-release/613939 | 3,277,167 | 877,729.5 | 890,520.5 | 907,666.5 | 889,604.5 | 897,041 | 928,771 | 471,396 |
| development | 3.13.18 | project/project/project-release/928817 | 3,646,875 | 1,041,292 | 1,002,937.5 | 1,005,542 | 1,084,458.5 | 1,137,541.5 | 1,014,854.5 | 535,437.5 |
| development | 3.13.18 | project/project/project-review/613939 | 16,639,666.5 | 10,825,645.5 | 10,774,687.5 | 10,781,187.5 | 10,924,771 | 10,878,542 | 11,033,125.5 | 2,142,458.5 |
| development | 3.13.18 | project/project/project-review/928817 | 17,471,437.5 | 11,086,354 | 12,141,583.5 | 11,787,292 | 11,153,292 | 12,817,896 | 11,945,083.5 | 2,245,020.5 |
| development | 3.15.3 | new/I/content-rebuild/367183 | 5,155,333 | 626,500 | 614,666.5 | 667,291.5 | 628,145.5 | 612,813 | 626,771 | 261,437.5 |
| development | 3.15.3 | new/I/content-rebuild/706213 | 4,914,875.5 | 604,562.5 | 619,833.5 | 648,063 | 637,062.5 | 621,166.5 | 615,354.5 | 227,312 |
| development | 3.15.3 | new/J/morning-train-connections/367183 | 5,154,333.5 | 3,342,708.5 | 3,424,125 | 3,431,021 | 3,381,854.5 | 3,642,479 | 3,831,563 | 1,608,854 |
| development | 3.15.3 | new/J/morning-train-connections/706213 | 4,957,125 | 3,247,000 | 3,345,750 | 3,283,979 | 3,305,333.5 | 3,560,291.5 | 3,619,417 | 1,563,646 |
| development | 3.15.3 | new/K/tote-dispatch/367183 | 2,166,458.5 | 1,265,437.5 | 1,291,125 | 1,309,542 | 1,270,750 | 1,325,041.5 | 1,335,312.5 | 167,562.5 |
| development | 3.15.3 | new/K/tote-dispatch/706213 | 2,240,916.5 | 1,424,750 | 1,458,333 | 1,486,041.5 | 1,456,979 | 1,495,562.5 | 1,499,771 | 176,312.5 |
| development | 3.15.3 | new/L/catalogue-line-preview/367183 | 3,818,646 | 972,417 | 982,666.5 | 1,004,792 | 1,004,937.5 | 992,833.5 | 1,017,625 | 898,583.5 |
| development | 3.15.3 | new/L/catalogue-line-preview/706213 | 3,727,292 | 952,021 | 940,354 | 952,438 | 949,750 | 966,625.5 | 971,354 | 855,937.5 |
| development | 3.15.3 | new/M/factory-availability/367183 | 2,080,437.5 | 587,187.5 | 604,916.5 | 594,333.5 | 599,021 | 546,896 | 563,542 | 269,395.5 |
| development | 3.15.3 | new/M/factory-availability/706213 | 2,067,313 | 580,938 | 588,104.5 | 572,812.5 | 582,520.5 | 530,500 | 551,896 | 269,187.5 |
| development | 3.15.3 | new/N/corridor-comparison/367183 | 2,982,312 | 2,767,812.5 | 2,853,250 | 2,760,208 | 2,913,437.5 | 2,743,708.5 | 2,761,521 | 1,092,062.5 |
| development | 3.15.3 | new/N/corridor-comparison/706213 | 3,257,187.5 | 4,027,354 | 3,121,729 | 4,069,791.5 | 3,866,167 | 3,634,542 | 3,995,708.5 | 1,360,520.5 |
| development | 3.15.3 | new/O/automatic-playlist/367183 | 6,555,146 | 4,380,562.5 | 4,456,770.5 | 4,488,916.5 | 4,409,542 | 4,362,395.5 | 4,559,916.5 | 1,172,729 |
| development | 3.15.3 | new/O/automatic-playlist/706213 | 6,581,291.5 | 4,540,333.5 | 4,621,333.5 | 4,775,625 | 4,678,395.5 | 4,612,375 | 4,623,562.5 | 1,184,375 |
| development | 3.15.3 | new/P/checkout-visibility/367183 | 700,646 | 135,396 | 140,770.5 | 128,208 | 138,937.5 | 125,437.5 | 130,000.5 | 105,521 |
| development | 3.15.3 | new/P/checkout-visibility/706213 | 686,938 | 130,125 | 133,250 | 121,208.5 | 132,792 | 118,770.5 | 124,791.5 | 105,520.5 |
| development | 3.15.3 | new/Q/rack-temperatures/367183 | 4,454,979 | 5,064,458.5 | 5,264,124.5 | 4,857,166.5 | 5,267,354.5 | 5,016,375 | 5,120,812 | 1,573,125 |
| development | 3.15.3 | new/Q/rack-temperatures/706213 | 4,496,979.5 | 5,065,042 | 5,325,813 | 5,057,375 | 5,302,395.5 | 5,089,604 | 5,161,104.5 | 1,579,666.5 |
| development | 3.15.3 | new/R/gallery-translation-board/367183 | 9,331,854 | 1,400,646 | 1,429,041.5 | 1,355,625 | 1,421,500.5 | 1,365,812.5 | 1,399,417 | 692,687 |
| development | 3.15.3 | new/R/gallery-translation-board/706213 | 9,365,375 | 1,410,229.5 | 1,407,271 | 1,375,958.5 | 1,434,958.5 | 1,369,958.5 | 1,442,875 | 683,625.5 |
| development | 3.15.3 | new/S/icon-preview-edits/367183 | 11,248,521 | 7,538,354.5 | 7,571,875 | 7,796,229 | 7,726,896 | 8,063,375 | 8,230,438 | 561,958.5 |
| development | 3.15.3 | new/S/icon-preview-edits/706213 | 10,915,125 | 7,444,062.5 | 7,588,208 | 7,714,145.5 | 7,584,854.5 | 7,928,979.5 | 8,026,708.5 | 562,146.5 |
| development | 3.15.3 | previous/N/bottling-orders/613939 | 5,113,500 | 5,567,896 | 5,632,687 | 5,534,000 | 5,651,375 | 5,666,938 | 5,732,792 | 16,436,354 |
| development | 3.15.3 | previous/N/bottling-orders/928817 | 5,120,083.5 | 5,550,187.5 | 5,628,375.5 | 5,523,499.5 | 5,647,812.5 | 5,680,458.5 | 5,711,458.5 | 16,516,750 |
| development | 3.15.3 | previous/N/kitchen-quotes/613939 | 6,901,562 | 732,166.5 | 739,458.5 | 756,833.5 | 753,125 | 666,604 | 682,250.5 | 4,838,937.5 |
| development | 3.15.3 | previous/N/kitchen-quotes/928817 | 6,832,562.5 | 731,042 | 725,562.5 | 733,250.5 | 755,271 | 654,208.5 | 676,041.5 | 4,907,187.5 |
| development | 3.15.3 | previous/O/cafe-menu/613939 | 3,156,646 | 528,667 | 542,375 | 551,750 | 544,854 | 543,500 | 556,229.5 | 3,253,062.5 |
| development | 3.15.3 | previous/O/cafe-menu/928817 | 2,959,791.5 | 510,125 | 504,271 | 513,583.5 | 512,354.5 | 504,104.5 | 520,125 | 3,079,646 |
| development | 3.15.3 | previous/O/rail-preview/613939 | 6,088,562.5 | 6,194,708 | 6,404,145.5 | 6,285,917 | 6,156,500 | 6,207,312.5 | 6,354,542 | 17,785,645.5 |
| development | 3.15.3 | previous/O/rail-preview/928817 | 5,803,333.5 | 6,107,646 | 6,122,271 | 6,075,562.5 | 6,027,958.5 | 6,185,624.5 | 6,453,458.5 | 17,945,458 |
| development | 3.15.3 | previous/P/canvas-extent/613939 | 6,546,083 | 698,042 | 695,812.5 | 680,937.5 | 707,021 | 677,583.5 | 689,562.5 | 8,680,354.5 |
| development | 3.15.3 | previous/P/canvas-extent/928817 | 7,033,959 | 753,708.5 | 754,479.5 | 748,291.5 | 799,770.5 | 729,771 | 756,020.5 | 9,309,312.5 |
| development | 3.15.3 | previous/P/inspector-reflow/613939 | 7,162,937 | 6,275,354.5 | 6,401,604.5 | 6,763,020.5 | 6,364,979.5 | 6,726,021.5 | 6,773,542 | 22,875,125 |
| development | 3.15.3 | previous/P/inspector-reflow/928817 | 7,668,375.5 | 6,841,083 | 6,889,583.5 | 6,981,937.5 | 7,047,021 | 7,282,791.5 | 7,422,083 | 25,227,792 |
| development | 3.15.3 | previous/Q/airport-arrivals/613939 | 8,486,417 | 2,286,291.5 | 2,287,041.5 | 2,519,437.5 | 2,262,208.5 | 2,308,979.5 | 2,353,291.5 | 10,429,979 |
| development | 3.15.3 | previous/Q/airport-arrivals/928817 | 8,174,208.5 | 2,109,854.5 | 2,138,271 | 2,323,958 | 2,103,375 | 2,158,792 | 2,207,229.5 | 9,946,145.5 |
| development | 3.15.3 | previous/Q/evening-deadlines/613939 | 13,574,000 | 13,475,937 | 13,309,229 | 14,070,416.5 | 13,375,708.5 | 14,841,354 | 15,100,396 | 41,937,375.5 |
| development | 3.15.3 | previous/Q/evening-deadlines/928817 | 13,668,521 | 13,782,187.5 | 13,363,833 | 14,010,812 | 13,498,562 | 15,053,542 | 15,300,604.5 | 42,664,042 |
| development | 3.15.3 | previous/R/listing-import-checks/613939 | 11,603,396 | 12,608,875 | 12,793,333 | 12,119,667 | 12,663,937 | 12,273,020.5 | 12,353,645.5 | 33,754,104 |
| development | 3.15.3 | previous/R/listing-import-checks/928817 | 11,518,000.5 | 12,560,083 | 12,631,313 | 12,082,041.5 | 12,499,416.5 | 12,079,396 | 12,305,083.5 | 33,510,750.5 |
| development | 3.15.3 | previous/R/member-delivery-checks/613939 | 5,468,396 | 374,708 | 398,771 | 361,562.5 | 388,687.5 | 329,625 | 344,895.5 | 2,197,354 |
| development | 3.15.3 | previous/R/member-delivery-checks/928817 | 5,925,041.5 | 387,917 | 391,104.5 | 358,187.5 | 399,541.5 | 350,604 | 375,146 | 2,265,042 |
| development | 3.15.3 | previous/S/desk-assembly-quotes/613939 | 5,573,083.5 | 1,924,042 | 1,974,208.5 | 1,974,250 | 1,984,749.5 | 2,000,041 | 2,030,416.5 | 17,149,104 |
| development | 3.15.3 | previous/S/desk-assembly-quotes/928817 | 5,409,708.5 | 1,905,583.5 | 1,910,104 | 1,976,208.5 | 1,917,167 | 2,011,500 | 2,014,416 | 15,308,187.5 |
| development | 3.15.3 | previous/S/garment-shift-plans/613939 | 4,920,271 | 5,348,812.5 | 5,407,687.5 | 5,619,583 | 5,473,125.5 | 5,841,292 | 5,930,979 | 21,578,292 |
| development | 3.15.3 | previous/S/garment-shift-plans/928817 | 4,867,417 | 5,374,896 | 5,321,354 | 5,525,041.5 | 5,589,667 | 5,912,583.5 | 5,840,167 | 21,397,062.5 |
| development | 3.15.3 | project/project/project-release/613939 | 3,277,229.5 | 881,999.5 | 870,958.5 | 918,521 | 900,083.5 | 894,541.5 | 904,000 | 436,125 |
| development | 3.15.3 | project/project/project-release/928817 | 3,433,875 | 917,896 | 917,728.5 | 956,937.5 | 922,417 | 929,437 | 936,812.5 | 470,458 |
| development | 3.15.3 | project/project/project-review/613939 | 16,801,687 | 11,250,979 | 11,253,166.5 | 11,457,208 | 11,246,396 | 11,434,771 | 11,430,104.5 | 1,983,583.5 |
| development | 3.15.3 | project/project/project-review/928817 | 16,254,334 | 10,724,145.5 | 10,809,062.5 | 11,141,750 | 10,894,792 | 11,083,500 | 11,316,833.5 | 1,946,271 |

## Separate compilation and loading costs

| Group | CPython | Method | Build ms | Load ms |
|---|---:|---:|---:|---:|
| test | 3.13.18 | NativeDirect | 584.016 | 114.423 |
| test | 3.13.18 | Masked | 217.434 | 45.249 |
| test | 3.13.18 | A | 191.366 | 41.756 |
| test | 3.13.18 | B | 211.099 | 50.025 |
| test | 3.13.18 | D | 208.081 | 46.568 |
| test | 3.13.18 | E | 183.072 | 46.023 |
| test | 3.13.18 | Hybrid | 225.835 | 41.909 |
| test | 3.15.3 | NativeDirect | 973.855 | 216.281 |
| test | 3.15.3 | Masked | 276.768 | 42.453 |
| test | 3.15.3 | A | 212.556 | 43.319 |
| test | 3.15.3 | B | 227.650 | 48.369 |
| test | 3.15.3 | D | 230.030 | 48.981 |
| test | 3.15.3 | E | 299.368 | 91.399 |
| test | 3.15.3 | Hybrid | 260.756 | 48.798 |
| project | 3.13.18 | NativeDirect | 552.298 | 106.197 |
| project | 3.13.18 | Masked | 218.429 | 47.707 |
| project | 3.13.18 | A | 189.655 | 40.132 |
| project | 3.13.18 | B | 215.304 | 42.835 |
| project | 3.13.18 | D | 197.147 | 38.820 |
| project | 3.13.18 | E | 178.681 | 41.223 |
| project | 3.13.18 | Hybrid | 194.103 | 40.316 |
| project | 3.15.3 | NativeDirect | 207.898 | 45.825 |
| project | 3.15.3 | Masked | 194.980 | 48.995 |
| project | 3.15.3 | A | 208.630 | 44.071 |
| project | 3.15.3 | B | 203.500 | 47.892 |
| project | 3.15.3 | D | 193.132 | 44.157 |
| project | 3.15.3 | E | 195.064 | 41.060 |
| project | 3.15.3 | Hybrid | 217.714 | 39.142 |
| sealed | 3.13.18 | NativeDirect | 281.699 | 57.207 |
| sealed | 3.13.18 | Masked | 236.219 | 45.823 |
| sealed | 3.13.18 | A | 200.636 | 41.001 |
| sealed | 3.13.18 | B | 193.526 | 40.216 |
| sealed | 3.13.18 | D | 187.611 | 39.789 |
| sealed | 3.13.18 | E | 175.172 | 39.345 |
| sealed | 3.13.18 | Hybrid | 201.609 | 39.331 |
| sealed | 3.15.3 | NativeDirect | 1,039.442 | 117.810 |
| sealed | 3.15.3 | Masked | 221.385 | 46.205 |
| sealed | 3.15.3 | A | 227.916 | 43.120 |
| sealed | 3.15.3 | B | 221.335 | 43.083 |
| sealed | 3.15.3 | D | 277.359 | 47.875 |
| sealed | 3.15.3 | E | 227.939 | 42.318 |
| sealed | 3.15.3 | Hybrid | 227.958 | 45.011 |
| development | 3.13.18 | NativeDirect | 889.142 | 129.137 |
| development | 3.13.18 | Masked | 209.648 | 37.726 |
| development | 3.13.18 | A | 196.069 | 44.383 |
| development | 3.13.18 | B | 234.768 | 42.738 |
| development | 3.13.18 | D | 224.194 | 42.010 |
| development | 3.13.18 | E | 171.662 | 38.972 |
| development | 3.13.18 | Hybrid | 192.971 | 40.068 |
| development | 3.15.3 | NativeDirect | 627.462 | 112.969 |
| development | 3.15.3 | Masked | 212.363 | 38.942 |
| development | 3.15.3 | A | 184.729 | 40.871 |
| development | 3.15.3 | B | 214.720 | 39.263 |
| development | 3.15.3 | D | 197.726 | 40.968 |
| development | 3.15.3 | E | 201.398 | 40.457 |
| development | 3.15.3 | Hybrid | 191.611 | 39.885 |
