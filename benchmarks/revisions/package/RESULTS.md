# SnapshotReducer on complete byte snapshots

Whole scans each snapshot. Positional reuses 4,096-byte blocks at the same offset. V is the original chosen editor. Package means SnapshotReducer. Development and test reuse previously examined inputs. The four fresh programs were written independently for the [plan](PLAN.md). Each program has two seeds. These streams are synthetic.

The clock covers construction, detection, all answers and release with replies still available. First ends when the initial answer is ready. Each input contributes its median of eight balanced measurements after a warmup. Ratios divide baseline by package so above one favors the package. Sum divides summed medians. GM weights streams equally. Wins, ties and losses use the unrounded medians from the package perspective.

## Complete jobs

| Group | CPython | Baseline | Base ms | Package ms | Sum | GM | Wins | Ties | Losses | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| development | [3.13.18](py313.json) | Whole | 138.4575 | 68.4986 | 2.0213 | 2.0326 | 10 | 0 | 2 | 0.9626 | 3.3734 |
| development | [3.13.18](py313.json) | Positional | 88.2450 | 68.4986 | 1.2883 | 1.3667 | 9 | 0 | 3 | 0.7410 | 2.0741 |
| development | [3.13.18](py313.json) | V | 53.0839 | 68.4986 | 0.7750 | 0.9041 | 2 | 0 | 10 | 0.4885 | 1.3148 |
| development | [3.15.3](py315.json) | Whole | 137.6175 | 68.1684 | 2.0188 | 2.1096 | 10 | 0 | 2 | 0.9370 | 3.3886 |
| development | [3.15.3](py315.json) | Positional | 89.0223 | 68.1684 | 1.3059 | 1.4424 | 9 | 0 | 3 | 0.7228 | 2.1766 |
| development | [3.15.3](py315.json) | V | 50.5434 | 68.1684 | 0.7414 | 0.9393 | 2 | 0 | 10 | 0.4639 | 1.7711 |
| test | [3.13.18](py313.json) | Whole | 443.4836 | 183.8021 | 2.4128 | 1.9198 | 20 | 0 | 2 | 0.8836 | 4.5966 |
| test | [3.13.18](py313.json) | Positional | 179.9175 | 183.8021 | 0.9789 | 0.9728 | 9 | 0 | 13 | 0.4620 | 1.6609 |
| test | [3.13.18](py313.json) | V | 98.5173 | 183.8021 | 0.5360 | 0.7611 | 6 | 0 | 16 | 0.2784 | 2.9306 |
| test | [3.15.3](py315.json) | Whole | 265.8754 | 108.3962 | 2.4528 | 1.8841 | 20 | 0 | 2 | 0.7907 | 4.1632 |
| test | [3.15.3](py315.json) | Positional | 114.1895 | 108.3962 | 1.0534 | 0.9769 | 9 | 0 | 13 | 0.5416 | 1.7586 |
| test | [3.15.3](py315.json) | V | 66.7419 | 108.3962 | 0.6157 | 0.8065 | 6 | 0 | 16 | 0.3620 | 4.2805 |
| fresh | [3.13.18](py313.json) | Whole | 308.8424 | 115.0239 | 2.6850 | 1.9211 | 6 | 0 | 2 | 0.9341 | 6.6416 |
| fresh | [3.13.18](py313.json) | Positional | 279.0234 | 115.0239 | 2.4258 | 1.5909 | 4 | 0 | 4 | 0.9471 | 5.7755 |
| fresh | [3.13.18](py313.json) | V | 119.6994 | 115.0239 | 1.0406 | 1.0170 | 4 | 0 | 4 | 0.7083 | 1.6730 |
| fresh | [3.15.3](py315.json) | Whole | 201.8492 | 87.1583 | 2.3159 | 1.8805 | 6 | 0 | 2 | 0.9540 | 6.1236 |
| fresh | [3.15.3](py315.json) | Positional | 184.9911 | 87.1583 | 2.1225 | 1.5720 | 4 | 0 | 4 | 0.9445 | 5.4934 |
| fresh | [3.15.3](py315.json) | V | 94.1659 | 87.1583 | 1.0804 | 1.0575 | 4 | 0 | 4 | 0.7179 | 1.9793 |

## Through the first answer

| Group | CPython | Baseline | Base ms | Package ms | Sum | GM | Wins | Ties | Losses | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| development | [3.13.18](py313.json) | Whole | 2.6344 | 2.6039 | 1.0117 | 0.9922 | 6 | 0 | 6 | 0.9278 | 1.0308 |
| development | [3.13.18](py313.json) | Positional | 2.6796 | 2.6039 | 1.0291 | 1.0601 | 12 | 0 | 0 | 1.0056 | 1.2017 |
| development | [3.13.18](py313.json) | V | 2.8613 | 2.6039 | 1.0989 | 1.2586 | 12 | 0 | 0 | 1.0399 | 1.7212 |
| development | [3.15.3](py315.json) | Whole | 2.6179 | 2.6720 | 0.9797 | 0.9766 | 2 | 0 | 10 | 0.9395 | 1.0029 |
| development | [3.15.3](py315.json) | Positional | 2.7585 | 2.6720 | 1.0323 | 1.0700 | 12 | 0 | 0 | 1.0131 | 1.1425 |
| development | [3.15.3](py315.json) | V | 2.8992 | 2.6720 | 1.0850 | 1.2659 | 12 | 0 | 0 | 1.0284 | 1.5918 |
| test | [3.13.18](py313.json) | Whole | 7.4068 | 7.3351 | 1.0098 | 0.9815 | 4 | 0 | 18 | 0.9398 | 1.1028 |
| test | [3.13.18](py313.json) | Positional | 7.5817 | 7.3351 | 1.0336 | 1.0764 | 18 | 0 | 4 | 0.8425 | 1.3058 |
| test | [3.13.18](py313.json) | V | 8.2771 | 7.3351 | 1.1284 | 1.3592 | 18 | 0 | 4 | 0.9503 | 2.2088 |
| test | [3.15.3](py315.json) | Whole | 4.2932 | 4.3543 | 0.9860 | 0.9697 | 4 | 0 | 18 | 0.8993 | 1.0463 |
| test | [3.15.3](py315.json) | Positional | 4.4514 | 4.3543 | 1.0223 | 1.0716 | 16 | 0 | 6 | 0.7397 | 1.3345 |
| test | [3.15.3](py315.json) | V | 5.0236 | 4.3543 | 1.1537 | 1.3905 | 18 | 0 | 4 | 0.8999 | 2.1495 |
| fresh | [3.13.18](py313.json) | Whole | 6.0181 | 6.0349 | 0.9972 | 0.9964 | 2 | 0 | 6 | 0.9593 | 1.0275 |
| fresh | [3.13.18](py313.json) | Positional | 6.0064 | 6.0349 | 0.9953 | 1.0701 | 6 | 0 | 2 | 0.9675 | 1.1660 |
| fresh | [3.13.18](py313.json) | V | 6.1217 | 6.0349 | 1.0144 | 1.2066 | 6 | 0 | 2 | 0.9478 | 1.4551 |
| fresh | [3.15.3](py315.json) | Whole | 3.8715 | 3.9484 | 0.9805 | 0.9814 | 1 | 0 | 7 | 0.9578 | 1.0191 |
| fresh | [3.15.3](py315.json) | Positional | 4.0158 | 3.9484 | 1.0171 | 1.0878 | 7 | 0 | 1 | 0.9894 | 1.2816 |
| fresh | [3.15.3](py315.json) | V | 4.2985 | 3.9484 | 1.0887 | 1.2997 | 7 | 0 | 1 | 0.9991 | 1.8355 |

## Direct work and callback counts

Inputs and counts match on both runtimes. Discovery and matching can inspect additional bytes outside these callbacks. The per-revision bounds were checked independently for each package invocation.

| Group | Method | Snapshots | Scan bytes | Scan calls | Merge calls | No scan | Peak scans | Peak merges |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| development | Whole | 624 | 17180714 | 624 | 0 | 0 | 1 | 0 |
| development | Positional | 624 | 10643069 | 2816 | 3931 | 32 | 9 | 8 |
| development | V | 624 | 4391920 | 4323 | 8025 | 32 | 34 | 33 |
| development | SnapshotReducer | 624 | 6526422 | 1801 | 4709 | 32 | 32 | 31 |
| test | Whole | 1338 | 57714955 | 1338 | 0 | 0 | 1 | 0 |
| test | Positional | 1338 | 20850437 | 5459 | 13310 | 91 | 22 | 26 |
| test | V | 1338 | 7846680 | 7659 | 14632 | 96 | 85 | 91 |
| test | SnapshotReducer | 1338 | 16335972 | 3001 | 5778 | 92 | 32 | 31 |
| fresh | Whole | 434 | 12132358 | 434 | 0 | 0 | 1 | 0 |
| fresh | Positional | 434 | 9487489 | 2490 | 2719 | 24 | 10 | 9 |
| fresh | V | 434 | 6234588 | 6088 | 7142 | 24 | 39 | 38 |
| fresh | SnapshotReducer | 434 | 7018869 | 1192 | 2061 | 24 | 30 | 29 |

## Every stream on CPython [3.13.18](py313.json)

| Program and seed | Package ms | Whole / package | Positional / package | V / package | First package ms | Faster controls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| development/draft-undo/2871069 | 0.89473 | 2.8259 | 1.7582 | 0.8296 | 0.05608 | V |
| development/draft-undo/6547231 | 0.96779 | 2.8037 | 1.3966 | 0.9195 | 0.06325 | V |
| development/fresh-buffers/2871069 | 2.94002 | 0.9699 | 0.8208 | 1.2709 | 0.05154 | Whole, Positional |
| development/fresh-buffers/6547231 | 2.95385 | 0.9626 | 0.8435 | 1.3148 | 0.05669 | Whole, Positional |
| development/rolling-log/2871069 | 1.12727 | 2.4092 | 1.7412 | 0.9144 | 0.05677 | V |
| development/rolling-log/6547231 | 1.03242 | 2.5125 | 1.5978 | 0.9079 | 0.05333 | V |
| development/sensor-patches/2871069 | 12.18144 | 2.6648 | 1.6102 | 0.9818 | 0.56840 | V |
| development/sensor-patches/6547231 | 27.53229 | 1.0501 | 0.7410 | 0.4885 | 0.53633 | Positional, V |
| development/tile-reorder/2871069 | 8.61825 | 3.3734 | 2.0741 | 0.8712 | 0.54673 | V |
| development/tile-reorder/6547231 | 8.99804 | 3.2658 | 1.9100 | 0.8720 | 0.56277 | V |
| development/typing-burst/2871069 | 0.63850 | 1.9615 | 1.3823 | 0.8709 | 0.02742 | V |
| development/typing-burst/6547231 | 0.61396 | 1.8370 | 1.3741 | 0.8889 | 0.02458 | V |
| test/AC/source-newlines/3782451 | 5.58033 | 1.7936 | 0.7794 | 0.5170 | 0.16127 | Positional, V |
| test/AC/source-newlines/9136407 | 4.37735 | 2.1125 | 0.9714 | 0.6317 | 0.15900 | Positional, V |
| test/AD/ingest-log/3782451 | 1.36840 | 2.7977 | 1.0716 | 1.6290 | 0.04223 | — |
| test/AD/ingest-log/9136407 | 1.54127 | 2.5798 | 0.9510 | 1.4785 | 0.04423 | Positional |
| test/AE/byte-inventory/3782451 | 18.61006 | 3.3914 | 0.4620 | 0.2784 | 1.06815 | Positional, V |
| test/AE/byte-inventory/9136407 | 13.91673 | 4.5966 | 0.7164 | 0.3962 | 1.12648 | Positional, V |
| test/AF/harbor-prose/3782451 | 1.30167 | 1.1293 | 0.7721 | 0.9489 | 0.02725 | Positional, V |
| test/AF/harbor-prose/9136407 | 1.31829 | 1.1305 | 0.8262 | 0.9350 | 0.02813 | Positional, V |
| test/AG/signal-rise/3782451 | 21.29179 | 1.9622 | 1.0112 | 0.4338 | 0.67569 | V |
| test/AG/signal-rise/9136407 | 22.26075 | 1.9374 | 1.0075 | 0.4102 | 0.68683 | V |
| test/AH/device-success-run/3782451 | 1.29717 | 1.8724 | 1.0592 | 0.7817 | 0.05215 | V |
| test/AH/device-success-run/9136407 | 1.30112 | 1.9210 | 1.1695 | 0.7778 | 0.05423 | V |
| test/AI/signed-row-totals/3782451 | 18.47571 | 3.4873 | 1.6609 | 0.5419 | 0.96048 | V |
| test/AI/signed-row-totals/9136407 | 17.01408 | 3.5840 | 1.5899 | 0.5649 | 0.95802 | V |
| test/AJ/terrain-tiles/3782451 | 20.37996 | 1.2000 | 0.7545 | 0.5583 | 0.43579 | Positional, V |
| test/AJ/terrain-tiles/9136407 | 23.49113 | 1.2269 | 0.7196 | 0.5630 | 0.52085 | Positional, V |
| test/AK/todo-edits/3782451 | 1.01775 | 2.1618 | 1.4167 | 1.2014 | 0.03498 | — |
| test/AK/todo-edits/9136407 | 0.95296 | 2.2317 | 1.4612 | 1.1937 | 0.03258 | — |
| test/AL/binary-zero-count/3782451 | 0.83167 | 0.8836 | 0.9904 | 2.9306 | 0.01235 | Whole, Positional |
| test/AL/binary-zero-count/9136407 | 0.84019 | 0.8840 | 0.9794 | 2.9200 | 0.01273 | Whole, Positional |
| test/AM/quote-toggle/3782451 | 3.33202 | 1.8098 | 0.9568 | 0.4820 | 0.11785 | Positional, V |
| test/AM/quote-toggle/9136407 | 3.30173 | 1.8240 | 0.9633 | 0.5201 | 0.12385 | Positional, V |
| fresh/moving/pen-trace-bounds/174635 | 17.01187 | 6.6416 | 5.7755 | 0.7627 | 2.31213 | V |
| fresh/moving/pen-trace-bounds/851753 | 17.48062 | 6.4389 | 5.6892 | 0.7083 | 2.32725 | V |
| fresh/ordered/dry-spell-ledger/174635 | 2.25598 | 1.9849 | 1.3487 | 0.7550 | 0.08885 | V |
| fresh/ordered/dry-spell-ledger/851753 | 2.46348 | 1.7422 | 0.9953 | 0.7710 | 0.08648 | Positional, V |
| fresh/probes/loom-lift-audit/174635 | 32.93756 | 0.9341 | 0.9826 | 1.1134 | 0.50504 | Whole, Positional |
| fresh/probes/loom-lift-audit/851753 | 36.44177 | 0.9958 | 1.0229 | 1.1914 | 0.58115 | Whole |
| fresh/wholesale/export-line-endings/174635 | 3.31248 | 1.1830 | 0.9471 | 1.6395 | 0.08490 | Positional |
| fresh/wholesale/export-line-endings/851753 | 3.12015 | 1.1401 | 0.9772 | 1.6730 | 0.04915 | Positional |

## Every stream on CPython [3.15.3](py315.json)

| Program and seed | Package ms | Whole / package | Positional / package | V / package | First package ms | Faster controls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| development/draft-undo/2871069 | 0.90685 | 3.1154 | 1.9927 | 0.8026 | 0.06469 | V |
| development/draft-undo/6547231 | 0.89419 | 3.1429 | 1.6025 | 0.9200 | 0.06269 | V |
| development/fresh-buffers/2871069 | 1.55302 | 0.9382 | 0.8521 | 1.7116 | 0.02712 | Whole, Positional |
| development/fresh-buffers/6547231 | 1.45827 | 0.9370 | 0.8773 | 1.7711 | 0.02708 | Whole, Positional |
| development/rolling-log/2871069 | 0.94169 | 2.1613 | 1.6084 | 0.9105 | 0.04256 | V |
| development/rolling-log/6547231 | 0.94458 | 2.2573 | 1.4813 | 0.9118 | 0.04519 | V |
| development/sensor-patches/2871069 | 11.48517 | 2.5853 | 1.6469 | 0.9424 | 0.57648 | V |
| development/sensor-patches/6547231 | 30.91977 | 1.0280 | 0.7228 | 0.4639 | 0.60242 | Positional, V |
| development/tile-reorder/2871069 | 8.95712 | 3.3833 | 2.1766 | 0.8955 | 0.58921 | V |
| development/tile-reorder/6547231 | 8.97975 | 3.3886 | 1.9618 | 0.8769 | 0.57598 | V |
| development/typing-burst/2871069 | 0.54983 | 2.4945 | 1.6847 | 0.8470 | 0.02923 | V |
| development/typing-burst/6547231 | 0.57819 | 2.4338 | 1.6652 | 0.8724 | 0.02940 | V |
| test/AC/source-newlines/3782451 | 4.08275 | 1.7379 | 0.7201 | 0.5690 | 0.11548 | Positional, V |
| test/AC/source-newlines/9136407 | 3.32090 | 1.9031 | 0.8671 | 0.6919 | 0.11969 | Positional, V |
| test/AD/ingest-log/3782451 | 1.31598 | 2.9380 | 1.1386 | 1.5513 | 0.04156 | — |
| test/AD/ingest-log/9136407 | 1.62925 | 2.5278 | 0.9203 | 1.4171 | 0.05019 | Positional |
| test/AE/byte-inventory/3782451 | 8.01106 | 3.1939 | 0.5416 | 0.3620 | 0.43277 | Positional, V |
| test/AE/byte-inventory/9136407 | 6.41077 | 4.1632 | 0.7749 | 0.4872 | 0.46002 | Positional, V |
| test/AF/harbor-prose/3782451 | 1.31192 | 1.2087 | 0.7737 | 0.9234 | 0.02923 | Positional, V |
| test/AF/harbor-prose/9136407 | 1.25196 | 1.2198 | 0.8583 | 0.8761 | 0.02802 | Positional, V |
| test/AG/signal-rise/3782451 | 9.13573 | 1.9712 | 1.0003 | 0.4565 | 0.28979 | V |
| test/AG/signal-rise/9136407 | 9.12177 | 1.9856 | 1.0388 | 0.4607 | 0.30204 | V |
| test/AH/device-success-run/3782451 | 1.28235 | 1.9163 | 1.0796 | 0.7646 | 0.05450 | V |
| test/AH/device-success-run/9136407 | 1.24844 | 1.9979 | 1.2171 | 0.7717 | 0.05144 | V |
| test/AI/signed-row-totals/3782451 | 12.96969 | 3.8500 | 1.7586 | 0.5554 | 0.77456 | V |
| test/AI/signed-row-totals/9136407 | 14.51627 | 3.8380 | 1.5970 | 0.5340 | 0.82419 | V |
| test/AJ/terrain-tiles/3782451 | 10.88927 | 1.1454 | 0.7589 | 0.6402 | 0.22242 | Positional, V |
| test/AJ/terrain-tiles/9136407 | 12.54540 | 1.1996 | 0.7256 | 0.6312 | 0.26998 | Positional, V |
| test/AK/todo-edits/3782451 | 0.97333 | 2.2490 | 1.5471 | 1.1559 | 0.03469 | — |
| test/AK/todo-edits/9136407 | 0.92165 | 2.2983 | 1.5445 | 1.1353 | 0.03331 | — |
| test/AL/binary-zero-count/3782451 | 0.48698 | 0.7907 | 0.9867 | 4.2805 | 0.00704 | Whole, Positional |
| test/AL/binary-zero-count/9136407 | 0.51142 | 0.7986 | 0.9858 | 4.2597 | 0.00754 | Whole, Positional |
| test/AM/quote-toggle/3782451 | 3.84581 | 1.3165 | 0.7001 | 0.3829 | 0.11067 | Positional, V |
| test/AM/quote-toggle/9136407 | 2.61356 | 1.7912 | 0.9540 | 0.5241 | 0.09517 | Positional, V |
| fresh/moving/pen-trace-bounds/174635 | 10.86042 | 6.1236 | 5.4370 | 0.7614 | 1.38350 | V |
| fresh/moving/pen-trace-bounds/851753 | 10.96325 | 6.1148 | 5.4934 | 0.7179 | 1.41219 | V |
| fresh/ordered/dry-spell-ledger/174635 | 2.44769 | 2.0046 | 1.3472 | 0.7306 | 0.09931 | V |
| fresh/ordered/dry-spell-ledger/851753 | 2.58169 | 1.7953 | 1.0271 | 0.7563 | 0.09254 | V |
| fresh/probes/loom-lift-audit/174635 | 26.83494 | 0.9540 | 0.9886 | 1.1725 | 0.41421 | Whole, Positional |
| fresh/probes/loom-lift-audit/851753 | 29.09765 | 0.9716 | 0.9988 | 1.1813 | 0.46167 | Whole, Positional |
| fresh/wholesale/export-line-endings/174635 | 2.28256 | 1.1279 | 0.9445 | 1.8884 | 0.06075 | Positional |
| fresh/wholesale/export-line-endings/851753 | 2.09010 | 1.1100 | 0.9677 | 1.9793 | 0.02419 | Positional |

A method can lose when the whole operation is cheap, most content changes, or finding and maintaining reusable pieces costs too much. Measurements on a single host do not establish general timing bounds.
