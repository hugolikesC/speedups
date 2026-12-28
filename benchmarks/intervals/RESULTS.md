# One interval engine across three families

Direct uses Whole. Basic uses each family's simple baseline. Chosen is the family's fixed CPython 3.13 development selection. All four methods were measured again on the same inputs. Prior timings never enter these ratios.

The ms columns sum stream medians after one warmup and eight measured passes. Ratios divide control time by Generic time. Above one favors Generic. GM weights streams equally. Min, max and strict wins, ties and losses use individual streams from Generic's perspective.

Complete costs cover construction, all requests and release while replies are held. The first checkpoint includes construction and one answer. Development streams were already available. The test comparison uses the separate application streams. Two seeds share each application's code. Neither split guarantees a gain on different workloads or hardware.

## Development on CPython 3.13.18

Darwin arm64. Record SHA-256 364ff5eb4840af13dfd45dce1985cdd6cec1df39e33b786cbefd601005264433.

| Family | Chosen | Prior record SHA-256 |
| --- | --- | --- |
| sets | AP | 3a2ac7e2593058c2d32b2d0d016d3ff1b831d73c0013e18994827e57dff3a08c |
| runs | BL | b5d50c0a3b5e8ac2f48b7127c987e925fe42fdad557d33f630c4d669da1a3344 |
| lookups | CC | 9976b5b92cac60ff527be46e067ed9c9b5d3dd946860324392cae23de6524bcf |

### Complete streams

| Family | Control | Control ms | Generic ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| sets | Direct | 642.550374 | 311.501854 | 2.0627 | 2.7913 | 0.3180 | 49.7664 | 8 | 0 | 4 |
| sets | Basic | 381.596249 | 311.501854 | 1.2250 | 2.2224 | 0.5865 | 9.7583 | 8 | 0 | 4 |
| sets | Chosen | 81.615792 | 311.501854 | 0.2620 | 0.2464 | 0.0898 | 0.7083 | 0 | 0 | 12 |
| runs | Direct | 171.965396 | 55.421959 | 3.1028 | 4.8575 | 0.6532 | 55.9166 | 10 | 0 | 2 |
| runs | Basic | 63.271563 | 55.421959 | 1.1416 | 0.6416 | 0.2409 | 2.1627 | 2 | 0 | 10 |
| runs | Chosen | 7.482064 | 55.421959 | 0.1350 | 0.1508 | 0.0796 | 0.2119 | 0 | 0 | 12 |
| lookups | Direct | 153.019585 | 80.123228 | 1.9098 | 1.8597 | 0.6230 | 14.7245 | 8 | 0 | 4 |
| lookups | Basic | 39.232645 | 80.123228 | 0.4897 | 0.5183 | 0.3521 | 0.7758 | 0 | 0 | 12 |
| lookups | Chosen | 28.069251 | 80.123228 | 0.3503 | 0.2691 | 0.1304 | 0.5333 | 0 | 0 | 12 |
| All | Direct | 967.535356 | 447.047040 | 2.1643 | 2.9324 | 0.3180 | 55.9166 | 26 | 0 | 10 |
| All | Basic | 484.100457 | 447.047040 | 1.0829 | 0.9041 | 0.2409 | 9.7583 | 10 | 0 | 26 |
| All | Chosen | 117.167107 | 447.047040 | 0.2621 | 0.2154 | 0.0796 | 0.7083 | 0 | 0 | 36 |

### Construction through first reply

| Family | Control | Control ms | Generic ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| sets | Direct | 14.045105 | 8.936896 | 1.5716 | 1.5935 | 0.5390 | 11.9883 | 8 | 0 | 4 |
| sets | Basic | 9.479605 | 8.936896 | 1.0607 | 1.2487 | 0.7347 | 2.2696 | 9 | 0 | 3 |
| sets | Chosen | 8.862291 | 8.936896 | 0.9917 | 1.1922 | 0.5867 | 5.0851 | 7 | 0 | 5 |
| runs | Direct | 1.779043 | 5.339583 | 0.3332 | 0.6527 | 0.0641 | 6.5749 | 5 | 0 | 7 |
| runs | Basic | 0.735769 | 5.339583 | 0.1378 | 0.1381 | 0.0704 | 0.2139 | 0 | 0 | 12 |
| runs | Chosen | 0.988395 | 5.339583 | 0.1851 | 0.2208 | 0.1286 | 0.4751 | 0 | 0 | 12 |
| lookups | Direct | 1.617813 | 1.882562 | 0.8594 | 0.7772 | 0.5840 | 1.3728 | 2 | 0 | 10 |
| lookups | Basic | 2.508500 | 1.882562 | 1.3325 | 1.2467 | 0.4159 | 4.4032 | 6 | 0 | 6 |
| lookups | Chosen | 3.711042 | 1.882562 | 1.9713 | 1.7572 | 0.5319 | 6.9333 | 7 | 0 | 5 |
| All | Direct | 17.441960 | 16.159042 | 1.0794 | 0.9316 | 0.0641 | 11.9883 | 15 | 0 | 21 |
| All | Basic | 12.723875 | 16.159042 | 0.7874 | 0.5991 | 0.0704 | 4.4032 | 15 | 0 | 21 |
| All | Chosen | 13.561728 | 16.159042 | 0.8393 | 0.7734 | 0.1286 | 6.9333 | 14 | 0 | 22 |

### Every strict loss

Cells list faster controls and their time divided by Generic. A dash means none. Classification uses unrounded medians.

| Stream | Faster overall | Faster through first reply |
| --- | --- | --- |
| sets/coarse-ratings/346121 | Chosen 0.0898, Basic 0.5865, Direct 0.7519 | Chosen 0.8757 |
| sets/rank-drift/346121 | Chosen 0.4662 | - |
| sets/season-shift/346121 | Chosen 0.1113 | Direct 0.8734 |
| sets/steady-board/346121 | Chosen 0.2536 | Chosen 0.5867, Basic 0.7659 |
| sets/urgent-front/346121 | Chosen 0.2745 | - |
| sets/wide-refresh/346121 | Direct 0.3230, Chosen 0.6316, Basic 0.8100 | Direct 0.5785 |
| sets/coarse-ratings/680213 | Chosen 0.0926, Basic 0.6150, Direct 0.7737 | Chosen 0.8718 |
| sets/rank-drift/680213 | Chosen 0.5017 | - |
| sets/season-shift/680213 | Chosen 0.1095 | Direct 0.8626, Basic 0.9084, Chosen 0.9183 |
| sets/steady-board/680213 | Chosen 0.2871 | Chosen 0.6414, Basic 0.7347 |
| sets/urgent-front/680213 | Chosen 0.2369 | - |
| sets/wide-refresh/680213 | Direct 0.3180, Basic 0.6764, Chosen 0.7083 | Direct 0.5390 |
| runs/long-transients/346121 | Chosen 0.0884, Basic 0.5287 | Basic 0.0946, Chosen 0.1502, Direct 0.4483 |
| runs/mixed-gaps/346121 | Chosen 0.2119, Basic 0.4421 | Basic 0.1536, Chosen 0.2238, Direct 0.5272 |
| runs/quick-turns/346121 | Chosen 0.1032, Direct 0.6532 | Direct 0.0641, Basic 0.1403, Chosen 0.1602 |
| runs/routine-panel/346121 | Chosen 0.2017, Basic 0.6901 | Basic 0.1435, Chosen 0.1967 |
| runs/settling-levels/346121 | Chosen 0.1635, Basic 0.7364 | Basic 0.1396, Chosen 0.3377, Direct 0.6414 |
| runs/two-phase/346121 | Chosen 0.1911, Basic 0.2409 | Basic 0.1324, Chosen 0.4751 |
| runs/long-transients/680213 | Chosen 0.0796, Basic 0.7300 | Basic 0.0704, Chosen 0.1286, Direct 0.3860 |
| runs/mixed-gaps/680213 | Chosen 0.2098, Basic 0.4296 | Basic 0.1493, Chosen 0.1616, Direct 0.5101 |
| runs/quick-turns/680213 | Chosen 0.1364, Direct 0.8598 | Direct 0.0895, Basic 0.1568, Chosen 0.1975 |
| runs/routine-panel/680213 | Chosen 0.2076, Basic 0.8324 | Basic 0.1527, Chosen 0.2209 |
| runs/settling-levels/680213 | Chosen 0.1325, Basic 0.7322 | Basic 0.2139, Chosen 0.2596 |
| runs/two-phase/680213 | Chosen 0.1807, Basic 0.2803 | Basic 0.1653, Chosen 0.3350 |
| lookups/bookmarked-pages/346121 | Chosen 0.1304, Basic 0.5928 | Basic 0.5869, Chosen 0.7477, Direct 0.8166 |
| lookups/broad-ranges/346121 | Chosen 0.2283, Basic 0.6527 | Basic 0.7120 |
| lookups/inspection-zoom/346121 | Chosen 0.2527, Basic 0.4374 | Basic 0.4778, Chosen 0.5765, Direct 0.6030 |
| lookups/short-slices/346121 | Chosen 0.5238, Direct 0.6230, Basic 0.7125 | Direct 0.5840 |
| lookups/sliding-trend/346121 | Chosen 0.3258, Basic 0.3521 | Direct 0.7449 |
| lookups/weekly-pages/346121 | Chosen 0.2827, Basic 0.4543, Direct 0.8291 | Direct 0.8037 |
| lookups/bookmarked-pages/680213 | Chosen 0.1476, Basic 0.6992 | Basic 0.7430, Chosen 0.8731 |
| lookups/broad-ranges/680213 | Chosen 0.1835, Basic 0.5020 | Basic 0.4159, Chosen 0.6964, Direct 0.8904 |
| lookups/inspection-zoom/680213 | Chosen 0.2374, Basic 0.3870 | Basic 0.4376, Chosen 0.5319, Direct 0.6256 |
| lookups/short-slices/680213 | Chosen 0.5333, Direct 0.6489, Basic 0.7758 | Direct 0.6035 |
| lookups/sliding-trend/680213 | Basic 0.3781, Chosen 0.4399 | Direct 0.7727 |
| lookups/weekly-pages/680213 | Chosen 0.2634, Basic 0.4896, Direct 0.8390 | Direct 0.7579 |

## Development on CPython 3.15.3

Darwin arm64. Record SHA-256 5c51da7c46e3724164de4087cc7bb8fee05bb3af14e27a15b2225eead5ba3dbd.

| Family | Chosen | Prior record SHA-256 |
| --- | --- | --- |
| sets | AP | 17c9eef6e09c30d8e1efd7823c827bc359164069efdf2885b9bef9d36a7b5796 |
| runs | BL | 092ca3e74e4e2889c7332e1bf1e94eeb6be77f8baf6f6cf8272c6e84afaefc77 |
| lookups | CC | 91d29773f6ceb473c22a10138e7fd1d1ad4ff64786b974a068995f97aeefb782 |

### Complete streams

| Family | Control | Control ms | Generic ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| sets | Direct | 666.612375 | 318.990562 | 2.0898 | 2.9505 | 0.3878 | 51.9316 | 7 | 0 | 5 |
| sets | Basic | 396.423083 | 318.990562 | 1.2427 | 2.2610 | 0.5959 | 8.4485 | 8 | 0 | 4 |
| sets | Chosen | 76.059186 | 318.990562 | 0.2384 | 0.2240 | 0.0748 | 0.7682 | 0 | 0 | 12 |
| runs | Direct | 139.127729 | 47.883251 | 2.9056 | 4.6301 | 0.6882 | 44.4585 | 10 | 0 | 2 |
| runs | Basic | 60.114500 | 47.883251 | 1.2554 | 0.6914 | 0.2689 | 2.1761 | 2 | 0 | 10 |
| runs | Chosen | 7.080584 | 47.883251 | 0.1479 | 0.1554 | 0.1090 | 0.2320 | 0 | 0 | 12 |
| lookups | Direct | 163.847687 | 81.790543 | 2.0033 | 2.0190 | 0.6957 | 15.7722 | 7 | 0 | 5 |
| lookups | Basic | 38.438708 | 81.790543 | 0.4700 | 0.5291 | 0.2843 | 0.7863 | 0 | 0 | 12 |
| lookups | Chosen | 25.947125 | 81.790543 | 0.3172 | 0.2612 | 0.1275 | 0.5412 | 0 | 0 | 12 |
| All | Direct | 969.587791 | 448.664355 | 2.1611 | 3.0214 | 0.3878 | 51.9316 | 24 | 0 | 12 |
| All | Basic | 494.976292 | 448.664355 | 1.1032 | 0.9387 | 0.2689 | 8.4485 | 10 | 0 | 26 |
| All | Chosen | 109.086894 | 448.664355 | 0.2431 | 0.2087 | 0.0748 | 0.7682 | 0 | 0 | 36 |

### Construction through first reply

| Family | Control | Control ms | Generic ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| sets | Direct | 14.255688 | 8.989417 | 1.5858 | 1.6177 | 0.7132 | 10.8750 | 7 | 0 | 5 |
| sets | Basic | 9.889771 | 8.989417 | 1.1002 | 1.2552 | 0.7469 | 1.9303 | 9 | 0 | 3 |
| sets | Chosen | 8.399292 | 8.989417 | 0.9344 | 1.0715 | 0.4720 | 3.7279 | 5 | 0 | 7 |
| runs | Direct | 1.573897 | 4.893875 | 0.3216 | 0.6733 | 0.0711 | 5.8871 | 5 | 0 | 7 |
| runs | Basic | 0.694146 | 4.893875 | 0.1418 | 0.1471 | 0.0547 | 0.2177 | 0 | 0 | 12 |
| runs | Chosen | 1.071209 | 4.893875 | 0.2189 | 0.2528 | 0.1294 | 0.5012 | 0 | 0 | 12 |
| lookups | Direct | 1.752834 | 1.893917 | 0.9255 | 0.8325 | 0.5843 | 1.4882 | 2 | 0 | 10 |
| lookups | Basic | 2.670332 | 1.893917 | 1.4100 | 1.3174 | 0.4376 | 4.7437 | 6 | 0 | 6 |
| lookups | Chosen | 3.673916 | 1.893917 | 1.9399 | 1.7468 | 0.4999 | 7.0808 | 7 | 0 | 5 |
| All | Direct | 17.582418 | 15.777209 | 1.1144 | 0.9679 | 0.0711 | 10.8750 | 14 | 0 | 22 |
| All | Basic | 13.254249 | 15.777209 | 0.8401 | 0.6242 | 0.0547 | 4.7437 | 15 | 0 | 21 |
| All | Chosen | 13.144417 | 15.777209 | 0.8331 | 0.7792 | 0.1294 | 7.0808 | 12 | 0 | 24 |

### Every strict loss

Cells list faster controls and their time divided by Generic. A dash means none. Classification uses unrounded medians.

| Stream | Faster overall | Faster through first reply |
| --- | --- | --- |
| sets/coarse-ratings/346121 | Chosen 0.0768, Basic 0.6166, Direct 0.7931 | Chosen 0.8770 |
| sets/rank-drift/346121 | Chosen 0.4615 | Chosen 0.8050 |
| sets/season-shift/346121 | Chosen 0.1060 | Direct 0.8829, Basic 0.9560, Chosen 0.9649 |
| sets/steady-board/346121 | Chosen 0.2199 | Chosen 0.4720, Basic 0.7469 |
| sets/urgent-front/346121 | Chosen 0.2125 | - |
| sets/wide-refresh/346121 | Direct 0.3878, Chosen 0.7682, Basic 0.9004 | Direct 0.7229 |
| sets/coarse-ratings/680213 | Chosen 0.0748, Basic 0.5959, Direct 0.7618 | Chosen 0.9030 |
| sets/rank-drift/680213 | Chosen 0.4583 | Chosen 0.6893, Direct 0.9742 |
| sets/season-shift/680213 | Chosen 0.0952, Direct 0.9408 | Direct 0.9721 |
| sets/steady-board/680213 | Chosen 0.2404 | Chosen 0.4908, Basic 0.7749 |
| sets/urgent-front/680213 | Chosen 0.1986 | - |
| sets/wide-refresh/680213 | Direct 0.3911, Chosen 0.7609, Basic 0.8679 | Direct 0.7132 |
| runs/long-transients/346121 | Chosen 0.1090, Basic 0.6752 | Basic 0.1165, Chosen 0.2215, Direct 0.7590 |
| runs/mixed-gaps/346121 | Chosen 0.2320, Basic 0.5252 | Basic 0.1699, Chosen 0.2353, Direct 0.5406 |
| runs/quick-turns/346121 | Chosen 0.1434, Direct 0.8620 | Direct 0.0744, Basic 0.1688, Chosen 0.1995 |
| runs/routine-panel/346121 | Chosen 0.1852, Basic 0.7092 | Basic 0.1484, Chosen 0.2293 |
| runs/settling-levels/346121 | Chosen 0.1187, Basic 0.7499 | Basic 0.1604, Chosen 0.2948, Direct 0.6661 |
| runs/two-phase/346121 | Chosen 0.1816, Basic 0.2896 | Basic 0.1336, Chosen 0.4409 |
| runs/long-transients/680213 | Chosen 0.1173, Basic 0.7213 | Basic 0.0547, Chosen 0.1294, Direct 0.3012 |
| runs/mixed-gaps/680213 | Chosen 0.2286, Basic 0.5308 | Basic 0.1936, Chosen 0.2034, Direct 0.5627 |
| runs/quick-turns/680213 | Chosen 0.1320, Direct 0.6882 | Direct 0.0711, Basic 0.1503, Chosen 0.2555 |
| runs/routine-panel/680213 | Chosen 0.1780, Basic 0.7225 | Basic 0.1524, Chosen 0.2470 |
| runs/settling-levels/680213 | Chosen 0.1144, Basic 0.7830 | Basic 0.2177, Chosen 0.2639 |
| runs/two-phase/680213 | Chosen 0.1895, Basic 0.2689 | Basic 0.1826, Chosen 0.5012 |
| lookups/bookmarked-pages/346121 | Chosen 0.1275, Basic 0.5794 | Basic 0.6543, Chosen 0.8093, Direct 0.9724 |
| lookups/broad-ranges/346121 | Chosen 0.2245, Basic 0.7370 | Basic 0.7150 |
| lookups/inspection-zoom/346121 | Chosen 0.2572, Basic 0.4501 | Basic 0.4489, Chosen 0.4999, Direct 0.5843 |
| lookups/short-slices/346121 | Chosen 0.5412, Direct 0.6989, Basic 0.7837 | Direct 0.6758 |
| lookups/sliding-trend/346121 | Chosen 0.2837, Basic 0.2843, Direct 0.9826 | Direct 0.7498 |
| lookups/weekly-pages/346121 | Chosen 0.2820, Basic 0.4664, Direct 0.8441 | Direct 0.7706 |
| lookups/bookmarked-pages/680213 | Chosen 0.1472, Basic 0.7011 | Basic 0.7404, Chosen 0.8543 |
| lookups/broad-ranges/680213 | Chosen 0.1825, Basic 0.5717 | Basic 0.4467, Chosen 0.6784, Direct 0.9579 |
| lookups/inspection-zoom/680213 | Chosen 0.2319, Basic 0.4216 | Basic 0.4376, Chosen 0.5095, Direct 0.7306 |
| lookups/short-slices/680213 | Chosen 0.5316, Direct 0.6957, Basic 0.7863 | Direct 0.6180 |
| lookups/sliding-trend/680213 | Chosen 0.3290, Basic 0.3589 | Direct 0.8488 |
| lookups/weekly-pages/680213 | Chosen 0.2900, Basic 0.5055, Direct 0.8609 | Direct 0.8493 |

## Test on CPython 3.13.18

Darwin arm64. Record SHA-256 b87e6156ebb00bd7fe8b10c40e50646676616b78a9f685d67a6950b9340adb28.

| Family | Chosen | Prior record SHA-256 |
| --- | --- | --- |
| sets | AP | c4e2bf66b0ad1c5967f3dae5b9b7c6320e4d1a89a8b744ca7537a06a430e2393 |
| runs | BL | 5caa81f0e02c4490d859ad9d2eb26fc7ab8bcb0329f9944beaddb49b8b65952f |
| lookups | CC | 2b62ef75a1203f46b8726484db348c4f50dc0722bd1f25d4c4c70f75aa21c6e6 |

### Complete streams

| Family | Control | Control ms | Generic ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| sets | Direct | 844.212498 | 528.936689 | 1.5961 | 3.1227 | 0.4616 | 20.0830 | 16 | 0 | 6 |
| sets | Basic | 578.753833 | 528.936689 | 1.0942 | 1.7309 | 0.2133 | 5.8585 | 16 | 0 | 6 |
| sets | Chosen | 89.566374 | 528.936689 | 0.1693 | 0.1505 | 0.0608 | 0.4706 | 0 | 0 | 22 |
| runs | Direct | 244.724084 | 78.603690 | 3.1134 | 3.2540 | 1.5229 | 7.3750 | 22 | 0 | 0 |
| runs | Basic | 63.130124 | 78.603690 | 0.8031 | 0.6762 | 0.3681 | 1.3898 | 4 | 0 | 18 |
| runs | Chosen | 14.389606 | 78.603690 | 0.1831 | 0.1749 | 0.0911 | 0.2513 | 0 | 0 | 22 |
| lookups | Direct | 284.726271 | 134.811168 | 2.1120 | 2.0492 | 0.5719 | 6.0436 | 18 | 0 | 4 |
| lookups | Basic | 58.328103 | 134.811168 | 0.4327 | 0.4765 | 0.3398 | 0.8317 | 0 | 0 | 22 |
| lookups | Chosen | 26.630647 | 134.811168 | 0.1975 | 0.2223 | 0.0797 | 0.7691 | 0 | 0 | 22 |
| All | Direct | 1373.662853 | 742.351547 | 1.8504 | 2.7512 | 0.4616 | 20.0830 | 56 | 0 | 10 |
| All | Basic | 700.212060 | 742.351547 | 0.9432 | 0.8231 | 0.2133 | 5.8585 | 20 | 0 | 46 |
| All | Chosen | 130.586628 | 742.351547 | 0.1759 | 0.1802 | 0.0608 | 0.7691 | 0 | 0 | 66 |

### Construction through first reply

| Family | Control | Control ms | Generic ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| sets | Direct | 12.790395 | 13.742604 | 0.9307 | 1.0534 | 0.7869 | 6.5880 | 2 | 0 | 20 |
| sets | Basic | 8.036416 | 13.742604 | 0.5848 | 0.5559 | 0.3644 | 1.8977 | 4 | 0 | 18 |
| sets | Chosen | 10.423229 | 13.742604 | 0.7585 | 0.8140 | 0.5673 | 4.3377 | 2 | 0 | 20 |
| runs | Direct | 1.549227 | 2.704833 | 0.5728 | 0.3764 | 0.1147 | 1.4375 | 1 | 0 | 21 |
| runs | Basic | 0.418189 | 2.704833 | 0.1546 | 0.1542 | 0.0867 | 0.2533 | 0 | 0 | 22 |
| runs | Chosen | 0.529064 | 2.704833 | 0.1956 | 0.2596 | 0.1311 | 0.6564 | 0 | 0 | 22 |
| lookups | Direct | 5.993876 | 2.871123 | 2.0876 | 0.7585 | 0.2437 | 4.1787 | 8 | 0 | 14 |
| lookups | Basic | 2.610250 | 2.871123 | 0.9091 | 2.9533 | 0.4590 | 123.6119 | 11 | 0 | 11 |
| lookups | Chosen | 3.369940 | 2.871123 | 1.1737 | 3.8139 | 0.2985 | 211.3097 | 12 | 0 | 10 |
| All | Direct | 20.333499 | 19.318561 | 1.0525 | 0.6700 | 0.1147 | 6.5880 | 11 | 0 | 55 |
| All | Basic | 11.064854 | 19.318561 | 0.5728 | 0.6326 | 0.0867 | 123.6119 | 15 | 0 | 51 |
| All | Chosen | 14.322233 | 19.318561 | 0.7414 | 0.9306 | 0.1311 | 211.3097 | 14 | 0 | 52 |

### Every strict loss

Cells list faster controls and their time divided by Generic. A dash means none. Classification uses unrounded medians.

| Stream | Faster overall | Faster through first reply |
| --- | --- | --- |
| sets/AW/league-table/796553 | Chosen 0.0891 | Basic 0.3907, Chosen 0.6258, Direct 0.9196 |
| sets/AW/league-table/503111 | Chosen 0.0857 | Basic 0.3644, Chosen 0.5673, Direct 0.8748 |
| sets/AX/store-stockouts/796553 | Chosen 0.0976 | Basic 0.5063, Chosen 0.7645, Direct 0.7869 |
| sets/AX/store-stockouts/503111 | Chosen 0.1095 | Basic 0.4872, Chosen 0.7466, Direct 0.8138 |
| sets/AY/transit-delays/796553 | Chosen 0.4375 | Basic 0.4548, Chosen 0.7041, Direct 0.8548 |
| sets/AY/transit-delays/503111 | Chosen 0.4706 | Basic 0.4485, Chosen 0.6948, Direct 0.8715 |
| sets/AZ/hottest-device/796553 | Chosen 0.2522 | - |
| sets/AZ/hottest-device/503111 | Chosen 0.2791 | - |
| sets/BA/dispatch-queue/796553 | Chosen 0.2364, Direct 0.7356, Basic 0.9384 | Direct 0.8344, Chosen 0.9337 |
| sets/BA/dispatch-queue/503111 | Chosen 0.2292, Direct 0.7290, Basic 0.9201 | Direct 0.8515, Chosen 0.9236 |
| sets/BB/camera-frames/796553 | Basic 0.2180, Chosen 0.2269, Direct 0.4656 | Basic 0.3826, Chosen 0.5825, Direct 0.8444 |
| sets/BB/camera-frames/503111 | Basic 0.2133, Chosen 0.2292, Direct 0.4616 | Basic 0.4518, Chosen 0.5967, Direct 0.9630 |
| sets/BC/quiz-standings/796553 | Chosen 0.1297 | Basic 0.3827, Chosen 0.6332, Direct 0.8849 |
| sets/BC/quiz-standings/503111 | Chosen 0.1646 | Basic 0.3749, Chosen 0.6059, Direct 0.9264 |
| sets/BD/warehouse-movers/796553 | Chosen 0.0681, Basic 0.4439, Direct 0.8154 | Basic 0.4677, Chosen 0.6506, Direct 0.8742 |
| sets/BD/warehouse-movers/503111 | Chosen 0.0608, Basic 0.4608, Direct 0.8491 | Basic 0.4232, Chosen 0.6194, Direct 0.8819 |
| sets/BE/resource-requests/796553 | Chosen 0.0781 | Basic 0.7509, Direct 0.9105, Chosen 0.9447 |
| sets/BE/resource-requests/503111 | Chosen 0.0795 | Basic 0.6386, Direct 0.9316, Chosen 0.9470 |
| sets/BF/video-charts/796553 | Chosen 0.1790 | Basic 0.4378, Chosen 0.6197, Direct 0.9119 |
| sets/BF/video-charts/503111 | Chosen 0.1838 | Basic 0.4142, Chosen 0.6086, Direct 0.9059 |
| sets/BG/event-ratings/796553 | Chosen 0.1085 | Basic 0.4597, Chosen 0.6385, Direct 0.8909 |
| sets/BG/event-ratings/503111 | Chosen 0.1238 | Basic 0.4366, Chosen 0.6347, Direct 0.8541 |
| runs/BQ/device-power-budget/796553 | Chosen 0.1398, Basic 0.6868 | Basic 0.1215, Chosen 0.2428 |
| runs/BQ/device-power-budget/503111 | Chosen 0.1449, Basic 0.6535 | Basic 0.1481, Chosen 0.2758, Direct 0.8621 |
| runs/BR/thermostat-cycles/796553 | Chosen 0.2512, Basic 0.9832 | Basic 0.2109, Chosen 0.2258, Direct 0.3943 |
| runs/BR/thermostat-cycles/503111 | Chosen 0.2513, Basic 0.9790 | Basic 0.1383, Chosen 0.1963, Direct 0.2241 |
| runs/BS/tabbed-lines/796553 | Chosen 0.1638, Basic 0.4043 | Direct 0.1420, Basic 0.1561, Chosen 0.4114 |
| runs/BS/tabbed-lines/503111 | Chosen 0.1681, Basic 0.4059 | Basic 0.1915, Direct 0.2124, Chosen 0.5211 |
| runs/BT/conveyor-shifts/796553 | Chosen 0.1509, Basic 0.9008 | Basic 0.1518, Direct 0.1931, Chosen 0.3861 |
| runs/BT/conveyor-shifts/503111 | Chosen 0.1483, Basic 0.9346 | Direct 0.1808, Basic 0.1890, Chosen 0.4329 |
| runs/BU/elevator-stops/796553 | Chosen 0.2479, Basic 0.5151 | Direct 0.1461, Basic 0.1462, Chosen 0.4293 |
| runs/BU/elevator-stops/503111 | Chosen 0.2492, Basic 0.5276 | Direct 0.1147, Basic 0.1363, Chosen 0.3621 |
| runs/BV/arcade-streaks/796553 | Chosen 0.2382, Basic 0.4603 | Basic 0.1994, Chosen 0.2059, Direct 0.7476 |
| runs/BV/arcade-streaks/503111 | Chosen 0.2395, Basic 0.4546 | Chosen 0.2306, Basic 0.2533, Direct 0.7220 |
| runs/BW/queue-backlog/796553 | Chosen 0.2141, Basic 0.6098 | Basic 0.1518, Chosen 0.1601, Direct 0.9757 |
| runs/BW/queue-backlog/503111 | Chosen 0.2347, Basic 0.4841 | Basic 0.1283, Chosen 0.1686, Direct 0.5041 |
| runs/BX/label-printer/796553 | Chosen 0.1684 | Basic 0.1704, Chosen 0.2183, Direct 0.5027 |
| runs/BX/label-printer/503111 | Chosen 0.2227 | Chosen 0.1311, Basic 0.1683, Direct 0.3162 |
| runs/BY/drum-counter/796553 | Chosen 0.1361 | Basic 0.2166, Direct 0.2622, Chosen 0.6564 |
| runs/BY/drum-counter/503111 | Chosen 0.1184 | Basic 0.1132, Direct 0.1440, Chosen 0.3548 |
| runs/BZ/irrigation-meter/796553 | Chosen 0.0911, Basic 0.3681 | Basic 0.0968, Chosen 0.1420, Direct 0.9591 |
| runs/BZ/irrigation-meter/503111 | Chosen 0.0925, Basic 0.4709 | Basic 0.0867, Chosen 0.1422, Direct 0.5091 |
| runs/CA/billing-credits/796553 | Chosen 0.1742, Basic 0.5885 | Basic 0.1522, Chosen 0.2107, Direct 0.4569 |
| runs/CA/billing-credits/503111 | Chosen 0.1764, Basic 0.6095 | Basic 0.1730, Chosen 0.2160, Direct 0.6712 |
| lookups/CK/rolling-weather-lows/796553 | Chosen 0.2023, Basic 0.4073 | Direct 0.9221, Basic 0.9287 |
| lookups/CK/rolling-weather-lows/503111 | Chosen 0.1941, Basic 0.4153 | - |
| lookups/CL/meter-floor/796553 | Chosen 0.5006, Direct 0.5719, Basic 0.6387 | Direct 0.2464 |
| lookups/CL/meter-floor/503111 | Chosen 0.5391, Direct 0.5898, Basic 0.6421 | Direct 0.3629 |
| lookups/CM/terrain-profile/796553 | Chosen 0.0856, Basic 0.3913 | Basic 0.5783, Chosen 0.7555 |
| lookups/CM/terrain-profile/503111 | Chosen 0.0825, Basic 0.3733 | Basic 0.5737, Chosen 0.6798 |
| lookups/CN/strip-inspection/796553 | Chosen 0.0904, Basic 0.3769 | Basic 0.5223, Chosen 0.6419, Direct 0.7997 |
| lookups/CN/strip-inspection/503111 | Chosen 0.0881, Basic 0.3707 | Basic 0.6140, Chosen 0.7002, Direct 0.7706 |
| lookups/CO/order-windows/796553 | Chosen 0.3867, Basic 0.7846 | Direct 0.3658 |
| lookups/CO/order-windows/503111 | Chosen 0.3779, Basic 0.8317 | Direct 0.4050 |
| lookups/CP/machine-status/796553 | Chosen 0.4184, Basic 0.4465, Direct 0.8331 | Direct 0.2646 |
| lookups/CP/machine-status/503111 | Chosen 0.4243, Basic 0.4475, Direct 0.9168 | Direct 0.3473 |
| lookups/CQ/shelf-price-history/796553 | Chosen 0.1546, Basic 0.3898 | Chosen 0.5290, Basic 0.5439, Direct 0.9398 |
| lookups/CQ/shelf-price-history/503111 | Chosen 0.1384, Basic 0.4094 | Chosen 0.4123, Basic 0.5225 |
| lookups/CR/ops-log-windows/796553 | Chosen 0.1257, Basic 0.5617 | Basic 0.4780, Chosen 0.5818 |
| lookups/CR/ops-log-windows/503111 | Chosen 0.1303, Basic 0.5307 | Basic 0.5213, Chosen 0.6613 |
| lookups/CS/sparse-latency-floors/796553 | Basic 0.5766, Chosen 0.7356 | Direct 0.9672 |
| lookups/CS/sparse-latency-floors/503111 | Basic 0.5850, Chosen 0.7691 | Direct 0.3752 |
| lookups/CT/batch-schedules/796553 | Chosen 0.2149, Basic 0.3398 | Direct 0.3645 |
| lookups/CT/batch-schedules/503111 | Chosen 0.0797, Basic 0.3473 | Direct 0.2437 |
| lookups/CU/strip-local-lows/796553 | Chosen 0.2941, Basic 0.4917 | Chosen 0.2985, Basic 0.4590 |
| lookups/CU/strip-local-lows/503111 | Chosen 0.2795, Basic 0.4821 | Chosen 0.3802, Basic 0.4825 |

## Test on CPython 3.15.3

Darwin arm64. Record SHA-256 884f1e4f10f3394eb4de42bfe8ba1677c5ea6889750f429fa9cbe8f9ecab12cb.

| Family | Chosen | Prior record SHA-256 |
| --- | --- | --- |
| sets | AP | eacfe77ffc8b73415e65c3a0bf07d257c3bc0747425d5d8f64e878ddca6fe505 |
| runs | BL | f2a475c8f9e8ed990a72200575d1d0c284d8bc92e88a95222b6f561ea17c38d9 |
| lookups | CC | 721b80dffa993d138c8cd8dec0cf8adf82b497d917fc5346e6285abce321ab9a |

### Complete streams

| Family | Control | Control ms | Generic ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| sets | Direct | 825.711208 | 512.835540 | 1.6101 | 3.2094 | 0.5191 | 19.7454 | 16 | 0 | 6 |
| sets | Basic | 566.203833 | 512.835540 | 1.1041 | 1.7001 | 0.2276 | 4.9721 | 16 | 0 | 6 |
| sets | Chosen | 79.534604 | 512.835540 | 0.1551 | 0.1285 | 0.0530 | 0.4101 | 0 | 0 | 22 |
| runs | Direct | 191.549685 | 63.168771 | 3.0323 | 3.0496 | 1.5895 | 6.2324 | 22 | 0 | 0 |
| runs | Basic | 54.398980 | 63.168771 | 0.8612 | 0.7347 | 0.3893 | 1.4964 | 7 | 0 | 15 |
| runs | Chosen | 10.425624 | 63.168771 | 0.1650 | 0.1592 | 0.0939 | 0.2262 | 0 | 0 | 22 |
| lookups | Direct | 328.675542 | 148.984418 | 2.2061 | 2.2345 | 0.6422 | 7.2468 | 18 | 0 | 4 |
| lookups | Basic | 61.930208 | 148.984418 | 0.4157 | 0.4766 | 0.2792 | 0.8096 | 0 | 0 | 22 |
| lookups | Chosen | 27.934542 | 148.984418 | 0.1875 | 0.2166 | 0.0790 | 0.7604 | 0 | 0 | 22 |
| All | Direct | 1345.936434 | 724.988728 | 1.8565 | 2.7965 | 0.5191 | 19.7454 | 56 | 0 | 10 |
| All | Basic | 682.533022 | 724.988728 | 0.9414 | 0.8412 | 0.2276 | 4.9721 | 23 | 0 | 43 |
| All | Chosen | 117.894770 | 724.988728 | 0.1626 | 0.1642 | 0.0530 | 0.7604 | 0 | 0 | 66 |

### Construction through first reply

| Family | Control | Control ms | Generic ms | Sum ratio | GM | Min | Max | Wins | Ties | Losses |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| sets | Direct | 12.335563 | 13.288061 | 0.9283 | 1.0428 | 0.8174 | 5.3908 | 2 | 0 | 20 |
| sets | Basic | 7.864895 | 13.288061 | 0.5919 | 0.5341 | 0.3502 | 1.3058 | 4 | 0 | 18 |
| sets | Chosen | 9.044665 | 13.288061 | 0.6807 | 0.6828 | 0.4479 | 2.8569 | 2 | 0 | 20 |
| runs | Direct | 1.281562 | 2.161626 | 0.5929 | 0.3923 | 0.1496 | 1.3549 | 2 | 0 | 20 |
| runs | Basic | 0.363187 | 2.161626 | 0.1680 | 0.1715 | 0.0845 | 0.2802 | 0 | 0 | 22 |
| runs | Chosen | 0.456290 | 2.161626 | 0.2111 | 0.2738 | 0.1487 | 0.5902 | 0 | 0 | 22 |
| lookups | Direct | 6.962269 | 3.167539 | 2.1980 | 0.7497 | 0.2146 | 4.4669 | 8 | 0 | 14 |
| lookups | Basic | 2.834667 | 3.167539 | 0.8949 | 2.5790 | 0.3982 | 115.5536 | 11 | 0 | 11 |
| lookups | Chosen | 3.636979 | 3.167539 | 1.1482 | 3.2655 | 0.2887 | 194.3754 | 12 | 0 | 10 |
| All | Direct | 20.579396 | 18.617227 | 1.1054 | 0.6744 | 0.1496 | 5.3908 | 12 | 0 | 54 |
| All | Basic | 11.062750 | 18.617227 | 0.5942 | 0.6182 | 0.0845 | 115.5536 | 15 | 0 | 51 |
| All | Chosen | 13.137935 | 18.617227 | 0.7057 | 0.8483 | 0.1487 | 194.3754 | 14 | 0 | 52 |

### Every strict loss

Cells list faster controls and their time divided by Generic. A dash means none. Classification uses unrounded medians.

| Stream | Faster overall | Faster through first reply |
| --- | --- | --- |
| sets/AW/league-table/796553 | Chosen 0.0751 | Basic 0.3577, Chosen 0.4704, Direct 0.8704 |
| sets/AW/league-table/503111 | Chosen 0.0733 | Basic 0.3502, Chosen 0.4479, Direct 0.9009 |
| sets/AX/store-stockouts/796553 | Chosen 0.0715 | Basic 0.5344, Chosen 0.6548, Direct 0.9009 |
| sets/AX/store-stockouts/503111 | Chosen 0.0756 | Basic 0.4920, Chosen 0.5857, Direct 0.8185 |
| sets/AY/transit-delays/796553 | Chosen 0.4101 | Basic 0.4421, Chosen 0.6060, Direct 0.8795 |
| sets/AY/transit-delays/503111 | Chosen 0.4042 | Basic 0.4520, Chosen 0.5731, Direct 0.9091 |
| sets/AZ/hottest-device/796553 | Chosen 0.2089 | - |
| sets/AZ/hottest-device/503111 | Chosen 0.2215 | - |
| sets/BA/dispatch-queue/796553 | Chosen 0.2349, Direct 0.7238, Basic 0.9504 | Direct 0.8707, Chosen 0.9631 |
| sets/BA/dispatch-queue/503111 | Chosen 0.2304, Direct 0.7211, Basic 0.9625 | Direct 0.8174, Chosen 0.9624 |
| sets/BB/camera-frames/796553 | Chosen 0.1604, Basic 0.2276, Direct 0.5409 | Basic 0.4116, Chosen 0.5058, Direct 0.9303 |
| sets/BB/camera-frames/503111 | Chosen 0.1556, Basic 0.2297, Direct 0.5191 | Basic 0.4159, Chosen 0.4866, Direct 0.9441 |
| sets/BC/quiz-standings/796553 | Chosen 0.1111 | Basic 0.3718, Chosen 0.5135, Direct 0.8808 |
| sets/BC/quiz-standings/503111 | Chosen 0.1377 | Basic 0.3547, Chosen 0.4981, Direct 0.9514 |
| sets/BD/warehouse-movers/796553 | Chosen 0.0582, Basic 0.4456, Direct 0.8193 | Basic 0.4622, Chosen 0.5467, Direct 0.8711 |
| sets/BD/warehouse-movers/503111 | Chosen 0.0530, Basic 0.4486, Direct 0.8400 | Basic 0.4291, Chosen 0.5436, Direct 0.9008 |
| sets/BE/resource-requests/796553 | Chosen 0.0834 | Basic 0.7406, Direct 0.8646, Chosen 0.9006 |
| sets/BE/resource-requests/503111 | Chosen 0.0840 | Basic 0.6709, Direct 0.9045, Chosen 0.9585 |
| sets/BF/video-charts/796553 | Chosen 0.1673 | Basic 0.4269, Chosen 0.5321, Direct 0.8864 |
| sets/BF/video-charts/503111 | Chosen 0.1640 | Basic 0.4125, Chosen 0.5169, Direct 0.8851 |
| sets/BG/event-ratings/796553 | Chosen 0.0939 | Basic 0.4720, Chosen 0.5384, Direct 0.8982 |
| sets/BG/event-ratings/503111 | Chosen 0.0951 | Basic 0.4041, Chosen 0.4893, Direct 0.8462 |
| runs/BQ/device-power-budget/796553 | Chosen 0.1274, Basic 0.7465 | Basic 0.1326, Chosen 0.2585 |
| runs/BQ/device-power-budget/503111 | Chosen 0.1304, Basic 0.7034 | Basic 0.1332, Chosen 0.2551, Direct 0.8777 |
| runs/BR/thermostat-cycles/796553 | Chosen 0.2262 | Chosen 0.2227, Basic 0.2280, Direct 0.3929 |
| runs/BR/thermostat-cycles/503111 | Chosen 0.2137 | Basic 0.1676, Chosen 0.2186, Direct 0.2364 |
| runs/BS/tabbed-lines/796553 | Chosen 0.1527, Basic 0.4114 | Direct 0.1622, Basic 0.1983, Chosen 0.4954 |
| runs/BS/tabbed-lines/503111 | Chosen 0.1494, Basic 0.4163 | Direct 0.2169, Basic 0.2409, Chosen 0.5902 |
| runs/BT/conveyor-shifts/796553 | Chosen 0.1298, Basic 0.9871 | Direct 0.1667, Basic 0.1668, Chosen 0.4444 |
| runs/BT/conveyor-shifts/503111 | Chosen 0.1334 | Direct 0.1994, Basic 0.2423, Chosen 0.4233 |
| runs/BU/elevator-stops/796553 | Chosen 0.2123, Basic 0.5425 | Direct 0.2086, Basic 0.2158, Chosen 0.5609 |
| runs/BU/elevator-stops/503111 | Chosen 0.2093, Basic 0.5359 | Direct 0.1801, Basic 0.1983, Chosen 0.4866 |
| runs/BV/arcade-streaks/796553 | Chosen 0.2129, Basic 0.5171 | Chosen 0.2078, Basic 0.2254, Direct 0.6613 |
| runs/BV/arcade-streaks/503111 | Chosen 0.2125, Basic 0.5067 | Chosen 0.2147, Basic 0.2802, Direct 0.6715 |
| runs/BW/queue-backlog/796553 | Chosen 0.2021, Basic 0.6543 | Basic 0.1536, Chosen 0.1909, Direct 0.8756 |
| runs/BW/queue-backlog/503111 | Chosen 0.2070, Basic 0.6563 | Basic 0.1484, Chosen 0.1662 |
| runs/BX/label-printer/796553 | Chosen 0.1679 | Basic 0.1686, Chosen 0.1816, Direct 0.4894 |
| runs/BX/label-printer/503111 | Chosen 0.1872 | Chosen 0.1592, Basic 0.1924, Direct 0.3315 |
| runs/BY/drum-counter/796553 | Chosen 0.1089 | Basic 0.1361, Direct 0.1660, Chosen 0.3319 |
| runs/BY/drum-counter/503111 | Chosen 0.1086 | Direct 0.1496, Basic 0.1556, Chosen 0.3352 |
| runs/BZ/irrigation-meter/796553 | Chosen 0.0939, Basic 0.3893 | Basic 0.0845, Chosen 0.1487, Direct 0.8309 |
| runs/BZ/irrigation-meter/503111 | Chosen 0.0996, Basic 0.5019 | Basic 0.1092, Chosen 0.2291, Direct 0.5270 |
| runs/CA/billing-credits/796553 | Chosen 0.1691, Basic 0.6439 | Basic 0.1606, Chosen 0.2135, Direct 0.4517 |
| runs/CA/billing-credits/503111 | Chosen 0.1756, Basic 0.6149 | Basic 0.1753, Chosen 0.2633, Direct 0.6665 |
| lookups/CK/rolling-weather-lows/796553 | Chosen 0.1680, Basic 0.2792, Direct 0.8602 | Basic 0.9718 |
| lookups/CK/rolling-weather-lows/503111 | Chosen 0.1917, Basic 0.4243 | - |
| lookups/CL/meter-floor/796553 | Chosen 0.5249, Direct 0.6422, Basic 0.6915 | Direct 0.4150 |
| lookups/CL/meter-floor/503111 | Chosen 0.5502, Direct 0.6431, Basic 0.6920 | Direct 0.2146 |
| lookups/CM/terrain-profile/796553 | Chosen 0.0812, Basic 0.3876 | Basic 0.5343, Chosen 0.6549 |
| lookups/CM/terrain-profile/503111 | Chosen 0.0823, Basic 0.3844 | Basic 0.5426, Chosen 0.6115 |
| lookups/CN/strip-inspection/796553 | Chosen 0.0888, Basic 0.3775 | Basic 0.5494, Chosen 0.6408, Direct 0.9159 |
| lookups/CN/strip-inspection/503111 | Chosen 0.0803, Basic 0.3542 | Basic 0.5987, Chosen 0.6811, Direct 0.7490 |
| lookups/CO/order-windows/796553 | Chosen 0.3869, Basic 0.7847 | Direct 0.2741 |
| lookups/CO/order-windows/503111 | Chosen 0.3694, Basic 0.8096 | Direct 0.2411 |
| lookups/CP/machine-status/796553 | Chosen 0.4175, Basic 0.4596, Direct 0.9347 | Direct 0.3357 |
| lookups/CP/machine-status/503111 | Chosen 0.4013, Basic 0.4676 | Direct 0.3167 |
| lookups/CQ/shelf-price-history/796553 | Chosen 0.1391, Basic 0.3608 | Chosen 0.5184, Basic 0.5400, Direct 0.8901 |
| lookups/CQ/shelf-price-history/503111 | Chosen 0.1290, Basic 0.3724 | Chosen 0.3607, Basic 0.3982, Direct 0.7612 |
| lookups/CR/ops-log-windows/796553 | Chosen 0.1259, Basic 0.6034 | Basic 0.4500, Chosen 0.5417 |
| lookups/CR/ops-log-windows/503111 | Chosen 0.1276, Basic 0.5462 | Basic 0.5202, Chosen 0.6267 |
| lookups/CS/sparse-latency-floors/796553 | Basic 0.5974, Chosen 0.7410 | Direct 0.9872 |
| lookups/CS/sparse-latency-floors/503111 | Basic 0.6089, Chosen 0.7604 | Direct 0.3587 |
| lookups/CT/batch-schedules/796553 | Chosen 0.2268, Basic 0.3489 | Direct 0.3899 |
| lookups/CT/batch-schedules/503111 | Chosen 0.0790, Basic 0.3707 | Direct 0.2239 |
| lookups/CU/strip-local-lows/796553 | Chosen 0.2765, Basic 0.5082 | Chosen 0.2887, Basic 0.4544 |
| lookups/CU/strip-local-lows/503111 | Chosen 0.2843, Basic 0.5080 | Chosen 0.3864, Basic 0.4931 |
