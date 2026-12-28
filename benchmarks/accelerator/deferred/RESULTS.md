# Delayed admission for checked integer streams

**Decision** — Keep the current default. 18/18 applications and 42/42 jobs have matching complete evidence on both builds.

The [plan](PLAN.md) requires complete evidence, at least 5% less cumulative ordinary time, no cumulative adverse slowdown and a strict majority of normal-budget wins on each build. No single job may take over twice Eager’s time. The decision uses unrounded values. The maximum column is Deferred time divided by Eager time.

| Build | Ordinary | Adverse | Strict wins | Maximum | All conditions |
|---|---|---|---|---|---|
| 3.13 | no | yes | 23 | 3.280× | no |
| 3.15 | no | yes | 21 | 3.029× | no |

## Normal budget, 4,096 entries

Times in milliseconds sum full-stream medians. Direct is the plain Python control. Checked is the released zero-budget policy. Eager and Deferred use auto. E/D divides Eager time by Deferred time, so above one favors Deferred. W–T–L compares Deferred with Eager.

| Family | Traffic | Build | Direct | Checked | Eager | Deferred | E/D | W–T–L |
|---|---|---|---|---|---|---|---|---|
| All | ordinary | 3.13 | 50.0571 | 84.5628 | 29.1518 | 29.3150 | 0.994× | 14–0–4 |
| All | ordinary | 3.15 | 48.3909 | 82.7527 | 27.3728 | 28.0250 | 0.977× | 13–0–5 |
| All | adverse | 3.13 | 50.7529 | 84.5530 | 90.0441 | 87.0906 | 1.034× | 9–0–9 |
| All | adverse | 3.15 | 49.2407 | 82.7031 | 84.6514 | 81.9698 | 1.033× | 8–0–10 |
| PLAIN | ordinary | 3.13 | 14.3580 | 16.0525 | 3.1736 | 5.3753 | 0.590× | 3–0–3 |
| PLAIN | ordinary | 3.15 | 12.4923 | 13.8257 | 3.2101 | 5.0110 | 0.641× | 3–0–3 |
| PLAIN | adverse | 3.13 | 16.4720 | 18.2612 | 20.0992 | 21.1690 | 0.949× | 0–0–6 |
| PLAIN | adverse | 3.15 | 14.2636 | 15.9541 | 18.1620 | 18.2353 | 0.996× | 3–0–3 |
| WATCH | ordinary | 3.13 | 21.5570 | 39.5061 | 18.0299 | 16.5653 | 1.088× | 6–0–0 |
| WATCH | ordinary | 3.15 | 21.6394 | 39.5834 | 16.8260 | 16.0475 | 1.049× | 6–0–0 |
| WATCH | adverse | 3.13 | 22.0453 | 40.0044 | 43.9977 | 39.2242 | 1.122× | 5–0–1 |
| WATCH | adverse | 3.15 | 22.4422 | 39.9056 | 42.0663 | 38.3304 | 1.097× | 4–0–2 |
| RANK | ordinary | 3.13 | 14.1422 | 29.0043 | 7.9483 | 7.3744 | 1.078× | 5–0–1 |
| RANK | ordinary | 3.15 | 14.2592 | 29.3436 | 7.3367 | 6.9665 | 1.053× | 4–0–2 |
| RANK | adverse | 3.13 | 12.2356 | 26.2873 | 25.9472 | 26.6974 | 0.972× | 4–0–2 |
| RANK | adverse | 3.15 | 12.5349 | 26.8434 | 24.4231 | 25.4041 | 0.961× | 1–0–5 |

## Work outside the timer

Totals count actual score and post calls, in that order. Counts matched on both builds. Direct and Checked evaluate every input position.

| Traffic | Capacity | Positions | Eager | Deferred |
|---|---|---|---|---|
| ordinary | 4096 | 93308 | 13,534 / 5,667 | 23,020 / 17,894 |
| adverse | 4096 | 89443 | 63,750 / 32,671 | 66,776 / 50,067 |
| ordinary | 16 | 16472 | 15,408 / 10,695 | 5,361 / 4,817 |
| adverse | 1 | 14785 | 14,664 / 11,407 | 9,545 / 9,310 |

## Pressure repeats

Each repeat uses the identical payload as its normal-budget case. These jobs count for the maximum slowdown test only. All individual method columns below show full-stream median milliseconds.

| Slot | Application | Traffic | Cap | Build | Direct | Checked | Eager | Deferred | E/D |
|---|---|---|---|---|---|---|---|---|---|
| G | Photo caption pagination | ordinary | 16 | 3.13 | 4.0889 | 4.4325 | 5.3926 | 0.7640 | 7.058× |
| G | Photo caption pagination | ordinary | 16 | 3.15 | 3.4156 | 3.7829 | 4.7584 | 0.6631 | 7.176× |
| G | Photo caption pagination | adverse | 1 | 3.13 | 4.8130 | 5.1380 | 5.3804 | 5.7321 | 0.939× |
| G | Photo caption pagination | adverse | 1 | 3.15 | 3.9707 | 4.2544 | 4.5539 | 4.7361 | 0.962× |
| AO | Home meter import and export heatmap | ordinary | 16 | 3.13 | 1.0228 | 3.0985 | 3.9204 | 3.1282 | 1.253× |
| AO | Home meter import and export heatmap | ordinary | 16 | 3.15 | 0.9431 | 3.0224 | 3.6457 | 3.0587 | 1.192× |
| AO | Home meter import and export heatmap | adverse | 1 | 3.13 | 0.8285 | 2.3986 | 3.4911 | 2.3780 | 1.468× |
| AO | Home meter import and export heatmap | adverse | 1 | 3.15 | 0.7625 | 2.4208 | 3.1879 | 2.2956 | 1.389× |
| BW | Retail express carton allocation | ordinary | 16 | 3.13 | 3.3906 | 5.9655 | 7.3186 | 2.3736 | 3.083× |
| BW | Retail express carton allocation | ordinary | 16 | 3.15 | 3.6694 | 6.3752 | 7.1650 | 2.3475 | 3.052× |
| BW | Retail express carton allocation | adverse | 1 | 3.13 | 3.0429 | 5.6493 | 15.3689 | 2.7077 | 5.676× |
| BW | Retail express carton allocation | adverse | 1 | 3.15 | 3.4639 | 6.1025 | 15.8902 | 2.7673 | 5.742× |

## All primary streams

| Slot | Application | Traffic | Cap | Build | Direct | Checked | Eager | Deferred | E/D |
|---|---|---|---|---|---|---|---|---|---|
| G | Photo caption pagination | ordinary | 4096 | 3.13 | 4.1212 | 4.4283 | 0.4256 | 0.3907 | 1.089× |
| G | Photo caption pagination | ordinary | 4096 | 3.15 | 3.5072 | 3.7772 | 0.4419 | 0.3847 | 1.149× |
| G | Photo caption pagination | adverse | 4096 | 3.13 | 4.7715 | 5.1163 | 5.5397 | 5.5725 | 0.994× |
| G | Photo caption pagination | adverse | 4096 | 3.15 | 4.0804 | 4.4341 | 4.9409 | 4.7077 | 1.050× |
| H | Campground daily service staffing | ordinary | 4096 | 3.13 | 2.4449 | 5.0714 | 1.5426 | 1.3893 | 1.110× |
| H | Campground daily service staffing | ordinary | 4096 | 3.15 | 2.5547 | 5.1594 | 1.4150 | 1.3689 | 1.034× |
| H | Campground daily service staffing | adverse | 4096 | 3.13 | 2.2258 | 4.6253 | 5.7379 | 5.3176 | 1.079× |
| H | Campground daily service staffing | adverse | 4096 | 3.15 | 2.2887 | 4.7294 | 5.2801 | 5.0427 | 1.047× |
| I | Garden centre rain display | ordinary | 4096 | 3.13 | 1.6849 | 3.6343 | 0.8750 | 0.7091 | 1.234× |
| I | Garden centre rain display | ordinary | 4096 | 3.15 | 1.6020 | 3.6280 | 0.8238 | 0.6494 | 1.269× |
| I | Garden centre rain display | adverse | 4096 | 3.13 | 1.4143 | 3.2208 | 2.5211 | 2.3980 | 1.051× |
| I | Garden centre rain display | adverse | 4096 | 3.15 | 1.3772 | 3.2772 | 2.2664 | 2.1633 | 1.048× |
| Y | Printer farm batch reservation minutes | ordinary | 4096 | 3.13 | 2.2094 | 2.5657 | 0.5974 | 1.9596 | 0.305× |
| Y | Printer farm batch reservation minutes | ordinary | 4096 | 3.15 | 2.0548 | 2.3003 | 0.5927 | 1.7950 | 0.330× |
| Y | Printer farm batch reservation minutes | adverse | 4096 | 3.13 | 2.3826 | 2.6830 | 2.9792 | 3.2191 | 0.925× |
| Y | Printer farm batch reservation minutes | adverse | 4096 | 3.15 | 2.2060 | 2.5118 | 2.8542 | 2.8976 | 0.985× |
| Z | Source browser index refresh badges | ordinary | 4096 | 3.13 | 2.1042 | 5.1563 | 0.5324 | 0.4015 | 1.326× |
| Z | Source browser index refresh badges | ordinary | 4096 | 3.15 | 2.1260 | 5.0880 | 0.4970 | 0.3694 | 1.346× |
| Z | Source browser index refresh badges | adverse | 4096 | 3.13 | 2.1806 | 5.3520 | 1.7380 | 1.7816 | 0.975× |
| Z | Source browser index refresh badges | adverse | 4096 | 3.15 | 2.2676 | 5.3360 | 1.6324 | 1.6658 | 0.980× |
| AA | Home energy report panels | ordinary | 4096 | 3.13 | 1.5074 | 3.3009 | 1.5241 | 1.3704 | 1.112× |
| AA | Home energy report panels | ordinary | 4096 | 3.15 | 1.3899 | 3.1318 | 1.2990 | 1.3333 | 0.974× |
| AA | Home energy report panels | adverse | 4096 | 3.13 | 1.9823 | 4.3397 | 5.3327 | 5.1962 | 1.026× |
| AA | Home energy report panels | adverse | 4096 | 3.15 | 1.8354 | 4.1082 | 4.7027 | 4.7204 | 0.996× |
| AN | Source index block requests | ordinary | 4096 | 3.13 | 1.1102 | 1.4096 | 0.3769 | 0.3364 | 1.120× |
| AN | Source index block requests | ordinary | 4096 | 3.15 | 1.0285 | 1.2728 | 0.3820 | 0.3200 | 1.194× |
| AN | Source index block requests | adverse | 4096 | 3.13 | 1.1178 | 1.3936 | 1.8396 | 2.2305 | 0.825× |
| AN | Source index block requests | adverse | 4096 | 3.15 | 1.0347 | 1.2859 | 1.6851 | 2.0169 | 0.836× |
| AO | Home meter import and export heatmap | ordinary | 4096 | 3.13 | 1.0374 | 3.0582 | 3.2181 | 2.8605 | 1.125× |
| AO | Home meter import and export heatmap | ordinary | 4096 | 3.15 | 0.9388 | 3.0752 | 2.8321 | 2.5372 | 1.116× |
| AO | Home meter import and export heatmap | adverse | 4096 | 3.13 | 0.8200 | 2.4479 | 3.0416 | 2.8590 | 1.064× |
| AO | Home meter import and export heatmap | adverse | 4096 | 3.15 | 0.7970 | 2.5292 | 2.7307 | 2.7396 | 0.997× |
| AP | Theatre rehearsal booking shortlist | ordinary | 4096 | 3.13 | 1.4592 | 4.0361 | 1.2508 | 1.0874 | 1.150× |
| AP | Theatre rehearsal booking shortlist | ordinary | 4096 | 3.15 | 1.4179 | 3.9581 | 1.1144 | 0.9736 | 1.145× |
| AP | Theatre rehearsal booking shortlist | adverse | 4096 | 3.13 | 1.2853 | 3.4074 | 2.6854 | 2.5831 | 1.040× |
| AP | Theatre rehearsal booking shortlist | adverse | 4096 | 3.15 | 1.2810 | 3.4539 | 2.3432 | 2.3572 | 0.994× |
| BF | Office meeting equipment availability | ordinary | 4096 | 3.13 | 0.7345 | 0.9854 | 0.4959 | 0.8648 | 0.573× |
| BF | Office meeting equipment availability | ordinary | 4096 | 3.15 | 0.6645 | 0.8618 | 0.5050 | 0.7796 | 0.648× |
| BF | Office meeting equipment availability | adverse | 4096 | 3.13 | 0.8966 | 1.2351 | 1.3645 | 1.4613 | 0.934× |
| BF | Office meeting equipment availability | adverse | 4096 | 3.15 | 0.8189 | 1.0851 | 1.3583 | 1.2975 | 1.047× |
| BG | Model railway journey previews | ordinary | 4096 | 3.13 | 9.1201 | 12.5814 | 5.4066 | 5.1962 | 1.040× |
| BG | Model railway journey previews | ordinary | 4096 | 3.15 | 8.5984 | 12.2028 | 4.9331 | 4.8832 | 1.010× |
| BG | Model railway journey previews | adverse | 4096 | 3.13 | 10.5126 | 15.1258 | 20.0273 | 16.2106 | 1.235× |
| BG | Model railway journey previews | adverse | 4096 | 3.15 | 10.3083 | 14.4347 | 19.0836 | 15.5835 | 1.225× |
| BH | Book reprint planning board | ordinary | 4096 | 3.13 | 4.5393 | 8.4598 | 1.9409 | 1.8945 | 1.024× |
| BH | Book reprint planning board | ordinary | 4096 | 3.15 | 4.5494 | 8.5243 | 1.8401 | 1.7938 | 1.026× |
| BH | Book reprint planning board | adverse | 4096 | 3.13 | 3.0950 | 6.0273 | 7.9574 | 8.1609 | 0.975× |
| BH | Book reprint planning board | adverse | 4096 | 3.15 | 3.1553 | 6.1701 | 7.8137 | 7.9664 | 0.981× |
| BU | Model train timetable slots on two loops | ordinary | 4096 | 3.13 | 5.4825 | 5.7343 | 0.7762 | 0.7620 | 1.019× |
| BU | Model train timetable slots on two loops | ordinary | 4096 | 3.15 | 4.5242 | 4.6947 | 0.7810 | 0.7135 | 1.095× |
| BU | Model train timetable slots on two loops | adverse | 4096 | 3.13 | 6.3759 | 6.6369 | 6.9709 | 7.1042 | 0.981× |
| BU | Model train timetable slots on two loops | adverse | 4096 | 3.15 | 5.1821 | 5.4280 | 5.8374 | 5.8173 | 1.003× |
| BV | Paper packs for book collections | ordinary | 4096 | 3.13 | 1.7550 | 4.3041 | 1.6353 | 1.5382 | 1.063× |
| BV | Paper packs for book collections | ordinary | 4096 | 3.15 | 1.7737 | 4.4896 | 1.6778 | 1.5736 | 1.066× |
| BV | Paper packs for book collections | adverse | 4096 | 3.13 | 1.7018 | 4.1906 | 5.0486 | 5.0304 | 1.004× |
| BV | Paper packs for book collections | adverse | 4096 | 3.15 | 1.7555 | 4.3747 | 5.1759 | 5.1573 | 1.004× |
| BW | Retail express carton allocation | ordinary | 4096 | 3.13 | 3.3617 | 5.9538 | 0.8592 | 0.7063 | 1.217× |
| BW | Retail express carton allocation | ordinary | 4096 | 3.15 | 3.6961 | 6.2887 | 0.8666 | 0.6953 | 1.246× |
| BW | Retail express carton allocation | adverse | 4096 | 3.13 | 3.0671 | 5.7607 | 3.2004 | 3.1962 | 1.001× |
| BW | Retail express carton allocation | adverse | 4096 | 3.15 | 3.4454 | 6.1280 | 3.0780 | 3.1625 | 0.973× |
| CM | Library shelving and reservation work units | ordinary | 4096 | 3.13 | 0.7002 | 0.9292 | 0.5016 | 1.0619 | 0.472× |
| CM | Library shelving and reservation work units | ordinary | 4096 | 3.15 | 0.7132 | 0.9188 | 0.5075 | 1.0183 | 0.498× |
| CM | Library shelving and reservation work units | adverse | 4096 | 3.13 | 0.9277 | 1.1964 | 1.4053 | 1.5815 | 0.889× |
| CM | Library shelving and reservation work units | adverse | 4096 | 3.15 | 0.9416 | 1.2092 | 1.4861 | 1.4982 | 0.992× |
| CN | Layered drawing brush opacity previews | ordinary | 4096 | 3.13 | 5.0954 | 9.3347 | 5.6948 | 5.1796 | 1.099× |
| CN | Layered drawing brush opacity previews | ordinary | 4096 | 3.15 | 5.6477 | 9.5685 | 5.4711 | 5.3152 | 1.029× |
| CN | Layered drawing brush opacity previews | adverse | 4096 | 3.13 | 4.6045 | 8.2628 | 8.4042 | 8.0250 | 1.047× |
| CN | Layered drawing brush opacity previews | adverse | 4096 | 3.15 | 5.0250 | 8.5016 | 8.1635 | 8.1414 | 1.003× |
| CO | Television guide placement review | ordinary | 4096 | 3.13 | 1.5897 | 3.6194 | 1.4983 | 1.6066 | 0.933× |
| CO | Television guide placement review | ordinary | 4096 | 3.15 | 1.6040 | 3.8127 | 1.3927 | 1.5210 | 0.916× |
| CO | Television guide placement review | adverse | 4096 | 3.13 | 1.3915 | 3.5313 | 4.2502 | 5.1629 | 0.823× |
| CO | Television guide placement review | adverse | 4096 | 3.15 | 1.4406 | 3.7061 | 4.2192 | 5.0344 | 0.838× |

Source revision `092902708e788fbc608a4e945f7914eee6a18569` and seed 708173521. These are fixed published applications on a fresh draw. The candidate changes ranking and post caching as well as admission. The comparison cannot isolate their individual effects or predict arbitrary programs. Small differences can reflect timing noise.

[Reproduce](README.md) · [Source lock](sources.json) · [Admission](admission.json) · [3.13](py313.json) · [3.15](py315.json)
