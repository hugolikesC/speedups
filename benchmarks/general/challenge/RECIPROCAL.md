# Which new competitors improve on the earlier methods?

This follow-up question was chosen **after** reading the [original comparison](RESULTS.md). It uses the identical 198 recordings and keeps all 99 targets. The new competitors could study the proposed methods and adapt them. An improvement here can reflect specialization or more efficient use of the same idea. It requires further testing on new applications.

All ratios divide the faster earlier median on each input by the new competitor’s median. Use Direct, Strong and Optimized as the earlier methods, except in the column marked D+S. Above one favors the new competitor. Each ordinary geometric mean uses six inputs. Rank by the smaller mean across both builds. The original four gates in the [plan](PLAN.md) apply on each build before rounding. An exact tie in rank follows assignment order.

* **6/99** pass all gates against all three methods on both builds. BZ, CK, J, AT, CT, AP
* 87/99 have ordinary geometric means above one on both builds.
* 88/99 pass all gates when compared only with Direct and Strong.

Wins count ordinary inputs out of 12 across both interpreters. Adverse is the smallest of four ratios. Time is the smaller ordinary reference median in µs. Missed lists every gate missed on at least one build. D+S is the smaller ordinary geometric mean against the first two controls.

| Competitor | 3.13 | 3.15 | Wins | Adverse | Time | D+S | Missed |
|---|---:|---:|---:|---:|---:|---:|---|
| [BZ](BZ/review.md) | 3.2028 | 3.3709 | 12 | 1.9274 | 212.06 | 9.1935 | — |
| [CK](CK/review.md) | 3.0926 | 3.0389 | 12 | 2.4512 | 107.52 | 7.6324 | — |
| [J](J/review.md) | 2.7413 | 3.0103 | 12 | 1.2387 | 59.78 | 9.3989 | — |
| [AT](AT/review.md) | 3.0463 | 2.6296 | 12 | 2.4413 | 66.33 | 9.0634 | — |
| [CT](CT/review.md) | 2.5252 | 2.8179 | 12 | 25.2586 | 158.92 | 4.3300 | — |
| [AP](AP/review.md) | 2.4523 | 2.5443 | 12 | 0.8244 | 119.61 | 6.8499 | — |
| [CO](CO/review.md) | 2.2571 | 2.6124 | 12 | 23.9523 | 40.06 | 25.6421 | duration |
| [AO](AO/review.md) | 2.1945 | 2.4839 | 12 | 4.7223 | 46.22 | 7.1103 | duration |
| [BF](BF/review.md) | 2.3816 | 2.1804 | 12 | 25.0553 | 23.08 | 7.8817 | duration |
| [CL](CL/review.md) | 1.9573 | 1.9853 | 12 | 1.5535 | 142.44 | 4.9228 | 2× |
| [AM](AM/review.md) | 2.0358 | 1.9202 | 12 | 0.9532 | 169.24 | 4.8874 | 2× |
| [A](A/review.md) | 1.8487 | 2.0749 | 12 | 2.7260 | 44.70 | 4.3866 | 2×, duration |
| [CP](CP/review.md) | 1.8353 | 1.9291 | 11 | 1.0323 | 30.50 | 5.0740 | 2×, wins, duration |
| [CN](CN/review.md) | 2.0164 | 1.7466 | 11 | 2.2239 | 199.13 | 4.5353 | 2×, wins |
| [CF](CF/review.md) | 1.7344 | 1.8950 | 12 | 0.9770 | 240.58 | 3.5475 | 2× |
| [AL](AL/review.md) | 1.7585 | 1.7295 | 12 | 1.7888 | 63.06 | 5.1472 | 2× |
| [R](R/review.md) | 1.7224 | 2.0324 | 11 | 1.9074 | 219.58 | 3.6710 | 2×, wins |
| [CB](CB/review.md) | 1.7192 | 1.8582 | 12 | 0.9950 | 33.36 | 12.4094 | 2×, duration |
| [BA](BA/review.md) | 1.6979 | 1.7760 | 12 | 0.9661 | 336.52 | 1.9605 | 2× |
| [P](P/review.md) | 1.8122 | 1.6889 | 12 | 1.7284 | 100.08 | 5.0377 | 2× |
| [BG](BG/review.md) | 1.6774 | 1.7092 | 12 | 0.8161 | 167.63 | 5.5485 | 2× |
| [AK](AK/review.md) | 1.6213 | 1.6344 | 12 | 1.2958 | 132.70 | 4.6529 | 2× |
| [H](H/review.md) | 1.8177 | 1.5838 | 12 | 1.5199 | 120.48 | 6.3187 | 2× |
| [AS](AS/review.md) | 1.5788 | 1.6049 | 12 | 1.0621 | 225.81 | 2.9260 | 2× |
| [AV](AV/review.md) | 1.5511 | 1.5975 | 12 | 2.6785 | 56.97 | 3.9244 | 2× |
| [Q](Q/review.md) | 1.5465 | 1.7185 | 10 | 0.5369 | 213.55 | 4.2979 | 2×, wins |
| [CD](CD/review.md) | 1.5451 | 1.7643 | 12 | 0.9991 | 100.70 | 5.6908 | 2× |
| [C](C/review.md) | 1.6431 | 1.5377 | 8 | 1.7355 | 13.14 | 5.5954 | 2×, wins, duration |
| [AH](AH/review.md) | 1.5261 | 1.7112 | 12 | 6.6917 | 156.74 | 2.9247 | 2× |
| [AD](AD/review.md) | 1.6503 | 1.5211 | 12 | 1.4587 | 45.50 | 9.2799 | 2×, duration |
| [U](U/review.md) | 1.5100 | 1.6531 | 9 | 1.1589 | 80.40 | 3.6293 | 2×, wins |
| [AG](AG/review.md) | 1.5389 | 1.4879 | 8 | 3.8498 | 120.41 | 3.2729 | 2×, wins |
| [BC](BC/review.md) | 1.6179 | 1.4745 | 12 | 1.1054 | 117.76 | 4.0948 | 2× |
| [AZ](AZ/review.md) | 1.4637 | 1.4698 | 8 | 2.0984 | 118.73 | 5.9543 | 2×, wins |
| [CE](CE/review.md) | 1.4779 | 1.4634 | 12 | 1.0749 | 61.44 | 2.0615 | 2× |
| [BW](BW/review.md) | 1.4798 | 1.4569 | 11 | 0.9431 | 183.78 | 3.4575 | 2×, wins |
| [AY](AY/review.md) | 1.4375 | 1.4938 | 12 | 1.0935 | 32.18 | 5.3958 | 2×, duration |
| [AI](AI/review.md) | 1.4275 | 1.5027 | 12 | 1.2692 | 73.62 | 2.8377 | 2× |
| [AA](AA/review.md) | 1.4269 | 1.5615 | 12 | 1.0064 | 5.69 | 9.1396 | 2×, duration |
| [CS](CS/review.md) | 1.4768 | 1.4255 | 12 | 0.9682 | 157.65 | 2.7237 | 2× |
| [AJ](AJ/review.md) | 1.4321 | 1.4253 | 12 | 4.8521 | 6.29 | 10.5753 | 2×, duration |
| [BM](BM/review.md) | 1.7215 | 1.3940 | 12 | 0.7826 | 95.27 | 7.6207 | 2× |
| [BI](BI/review.md) | 1.3929 | 1.8239 | 12 | 0.9275 | 119.40 | 2.9284 | 2× |
| [M](M/review.md) | 1.4467 | 1.3894 | 12 | 2.0765 | 62.70 | 7.7153 | 2× |
| [BP](BP/review.md) | 1.3863 | 1.5364 | 8 | 0.7248 | 35.34 | 4.2046 | 2×, wins, duration |
| [BU](BU/review.md) | 1.3698 | 1.4328 | 12 | 1.2909 | 60.71 | 4.9451 | 2× |
| [E](E/review.md) | 1.3532 | 1.3915 | 12 | 1.5569 | 44.48 | 7.7510 | 2×, duration |
| [F](F/review.md) | 1.4266 | 1.3525 | 10 | 1.0050 | 67.09 | 4.4393 | 2×, wins |
| [K](K/review.md) | 1.3733 | 1.3299 | 12 | 1.4480 | 244.82 | 2.4666 | 2× |
| [T](T/review.md) | 1.6272 | 1.3290 | 11 | 4.3317 | 268.77 | 5.0438 | 2×, wins |
| [AU](AU/review.md) | 1.3049 | 1.3078 | 10 | 10.3002 | 28.45 | 3.0197 | 2×, wins, duration |
| [W](W/review.md) | 1.4248 | 1.2982 | 10 | 3.8735 | 173.65 | 2.3743 | 2×, wins |
| [CA](CA/review.md) | 1.2832 | 1.4946 | 12 | 1.2403 | 68.95 | 2.7589 | 2× |
| [BJ](BJ/review.md) | 1.2580 | 1.3945 | 12 | 0.9729 | 213.24 | 3.9687 | 2× |
| [CU](CU/review.md) | 1.3887 | 1.2569 | 12 | 1.0668 | 88.12 | 2.5289 | 2× |
| [X](X/review.md) | 1.2520 | 1.5634 | 8 | 0.8508 | 46.30 | 3.1095 | 2×, wins, duration |
| [BT](BT/review.md) | 1.2443 | 1.4329 | 12 | 1.0054 | 176.66 | 3.0393 | 2× |
| [AW](AW/review.md) | 1.3092 | 1.2395 | 12 | 1.4103 | 42.53 | 2.7391 | 2×, duration |
| [AN](AN/review.md) | 1.2326 | 1.3518 | 11 | 0.8058 | 67.71 | 3.4457 | 2×, wins |
| [BS](BS/review.md) | 1.2409 | 1.2197 | 12 | 1.5248 | 68.65 | 2.1798 | 2× |
| [BL](BL/review.md) | 1.2135 | 1.6584 | 10 | 0.5471 | 532.80 | 4.8037 | 2×, wins |
| [BQ](BQ/review.md) | 1.4521 | 1.2077 | 8 | 4.9719 | 30.14 | 10.0013 | 2×, wins, duration |
| [D](D/review.md) | 1.2481 | 1.1969 | 11 | 1.0294 | 337.28 | 1.7504 | 2×, wins |
| [BX](BX/review.md) | 1.1949 | 1.3285 | 12 | 1.0965 | 21.29 | 4.8467 | 2×, duration |
| [O](O/review.md) | 1.1911 | 1.2344 | 10 | 2.4776 | 24.87 | 3.5507 | 2×, wins, duration |
| [BK](BK/review.md) | 1.1860 | 1.2293 | 9 | 25.7091 | 82.61 | 6.7733 | 2×, wins |
| [AF](AF/review.md) | 1.1762 | 1.2102 | 12 | 13.6582 | 62.77 | 1.9545 | 2× |
| [CG](CG/review.md) | 1.1996 | 1.1468 | 11 | 1.5198 | 1447.68 | 2.0804 | 2×, wins |
| [AQ](AQ/review.md) | 1.1454 | 1.2768 | 12 | 0.9861 | 35.82 | 8.1065 | 2×, duration |
| [BB](BB/review.md) | 1.1175 | 1.2495 | 10 | 0.7239 | 180.62 | 3.0422 | 2×, wins |
| [BR](BR/review.md) | 1.2578 | 1.1086 | 11 | 0.9491 | 95.94 | 3.3936 | 2×, wins |
| [B](B/review.md) | 1.1081 | 1.2059 | 8 | 1.7780 | 43.82 | 2.7614 | 2×, wins, duration |
| [N](N/review.md) | 1.0911 | 1.1300 | 8 | 1.2652 | 12.34 | 18.8826 | 2×, wins, duration |
| [BD](BD/review.md) | 1.0910 | 1.2618 | 11 | 5.1855 | 70.82 | 2.0414 | 2×, wins |
| [AR](AR/review.md) | 1.1278 | 1.0871 | 11 | 0.8360 | 321.26 | 2.7305 | 2×, wins |
| [CR](CR/review.md) | 1.1076 | 1.0804 | 10 | 3.3036 | 40.73 | 2.8959 | 2×, wins, duration |
| [AB](AB/review.md) | 1.0683 | 1.3434 | 9 | 1.6750 | 96.26 | 3.0523 | 2×, wins |
| [BV](BV/review.md) | 1.0678 | 1.1375 | 6 | 2.5507 | 417.23 | 2.1865 | 2×, wins |
| [AC](AC/review.md) | 1.0794 | 1.0634 | 12 | 0.8376 | 67.03 | 3.2704 | 2× |
| [BH](BH/review.md) | 1.4461 | 1.0629 | 8 | 0.4287 | 223.49 | 2.9310 | 2×, wins, adverse |
| [BO](BO/review.md) | 1.1913 | 1.0563 | 5 | 2.0162 | 36.72 | 3.4304 | 2×, wins, duration |
| [BE](BE/review.md) | 1.0519 | 1.0568 | 8 | 3.4850 | 198.48 | 3.1148 | 2×, wins |
| [I](I/review.md) | 1.0496 | 1.1389 | 9 | 1.3368 | 75.35 | 2.7331 | 2×, wins |
| [CH](CH/review.md) | 1.0443 | 1.0555 | 10 | 1.0499 | 439.35 | 2.1434 | 2×, wins |
| [BN](BN/review.md) | 1.1235 | 1.0270 | 8 | 0.6237 | 148.65 | 2.0757 | 2×, wins |
| [AE](AE/review.md) | 1.0155 | 1.1313 | 8 | 0.8806 | 122.47 | 1.8097 | 2×, wins |
| [Z](Z/review.md) | 1.0012 | 1.0310 | 7 | 1.4642 | 69.43 | 2.3467 | 2×, wins |
| [CM](CM/review.md) | 0.9990 | 1.0014 | 8 | 1.7248 | 20.70 | 2.8412 | 2×, wins, duration |
| [V](V/review.md) | 1.1482 | 0.9930 | 9 | 5.8449 | 101.43 | 2.1538 | 2×, wins |
| [L](L/review.md) | 0.9904 | 1.0033 | 6 | 1.4429 | 73.16 | 3.4874 | 2×, wins |
| [CC](CC/review.md) | 0.9708 | 1.2386 | 10 | 0.4536 | 80.02 | 4.1255 | 2×, wins, adverse |
| [AX](AX/review.md) | 0.9968 | 0.9613 | 5 | 1.2674 | 79.42 | 2.5632 | 2×, wins |
| [G](G/review.md) | 0.9539 | 1.0143 | 5 | 1.3740 | 65.62 | 3.2579 | 2×, wins |
| [Y](Y/review.md) | 0.9849 | 0.9406 | 2 | 1.0994 | 212.24 | 2.5374 | 2×, wins |
| [S](S/review.md) | 0.9503 | 0.9086 | 7 | 1.0851 | 156.93 | 3.8421 | 2×, wins |
| [CQ](CQ/review.md) | 0.9021 | 0.9004 | 0 | 5.0256 | 60.06 | 1.6816 | 2×, wins |
| [BY](BY/review.md) | 0.8525 | 0.9344 | 1 | 0.8634 | 36.79 | 1.4631 | 2×, wins, duration |
| [CJ](CJ/review.md) | 1.2716 | 0.7978 | 6 | 2.1909 | 93.49 | 2.4133 | 2×, wins |
| [CI](CI/review.md) | 0.8291 | 0.7615 | 2 | 0.5402 | 78.90 | 1.7835 | 2×, wins |

Regenerate this exploratory table with `python3 -B -S reciprocal.py` in a trusted checkout. See the [replay commands](README.md) for the underlying data.
