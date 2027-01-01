# A second pass at speeding up literal search

[Plan](PLAN.md) · [New data](transfer) · [Build](build.py) · [Measurement](compare.py) · [Times](measurements) · [Verification](audit.py)

On the 172 known jobs, [G](solvers/scan_G.go) ranked 1 of 27 in pass one. It was the fastest new proposal, ahead of [BW](solvers/scan_BW.go). We carried it forward at every size. The three earlier implementations were [Prior](../solvers/match_BY.go) (BY in the first experiment), [Trie](../solvers/match_BH.go) (BH) and [Pairs](../solvers/match_AE.go) (AE). Letters here refer to new proposals.

Across the 96 separate jobs, Prior took 1.137× and 1.133× as long as G. G beat Prior on 68 of 96 jobs in each pass. With 96 terms G also beat the strongest earlier method per job by more than 10% in both passes. At 512 and 1,024 terms it fell behind that stronger comparison. The earlier Trie implementation alone finished all 96 jobs faster in total than G.

G skips positions by checking a short window every one, two or three bytes. It puts each term in several buckets so every possible alignment still gets checked. The window can identify several different strings, so a full comparison decides each match. Too many failed checks trigger an Aho–Corasick search. This still has a setup cost. A large set of related terms can favor building the trie from the outset.

## Separate workloads

Each comparison divides the sum of per-job control medians by the sum for the chosen method. Above one favors the new method. Best of three takes the fastest earlier median separately for each input using hindsight. Each size includes 24 new synthetic jobs. The same 24 themes recur across sizes. None of these timings include a file read or program launch.

| Terms | Control | Pass 1 | Pass 2 | At least 1.10× twice |
| ---: | --- | ---: | ---: | --- |
| 16 | Prior | 1.634× | 1.544× | Yes |
| 16 | Best of three | 1.018× | 0.980× | No |
| 96 | Prior | 1.369× | 1.402× | Yes |
| 96 | Best of three | 1.178× | 1.189× | Yes |
| 512 | Prior | 1.205× | 1.216× | Yes |
| 512 | Best of three | 0.751× | 0.720× | No |
| 1,024 | Prior | 1.044× | 1.028× | No |
| 1,024 | Best of three | 0.606× | 0.595× | No |
| All | Prior | 1.137× | 1.133× | Yes |
| All | Best of three | 0.713× | 0.694× | No |

## Where the result reversed

Times are sums in milliseconds. Median, lowest and highest use individual ratios. The letters next to the extremes identify workloads in the transfer folder.

| Terms | Control | Pass | Control ms | G ms | Median | Lowest | Highest | Wins / ties / losses |
| ---: | --- | ---: | ---: | ---: | ---: | --- | --- | --- |
| 16 | Prior | 1 | 2.163 | 1.324 | 1.530× | BJ 1.174× | BP 3.490× | 24 / 0 / 0 |
| 16 | Prior | 2 | 2.167 | 1.404 | 1.500× | BD 1.133× | AY 2.172× | 24 / 0 / 0 |
| 16 | Best of three | 1 | 1.348 | 1.324 | 1.040× | BH 0.621× | AY 1.572× | 14 / 0 / 10 |
| 16 | Best of three | 2 | 1.376 | 1.404 | 0.976× | BH 0.715× | AY 1.566× | 11 / 0 / 13 |
| 96 | Prior | 1 | 23.264 | 17.000 | 1.218× | CJ 0.918× | AN 3.088× | 21 / 0 / 3 |
| 96 | Prior | 2 | 23.068 | 16.453 | 1.229× | CJ 0.914× | AN 3.162× | 21 / 0 / 3 |
| 96 | Best of three | 1 | 20.025 | 17.000 | 1.170× | BH 0.587× | AN 3.088× | 18 / 0 / 6 |
| 96 | Best of three | 2 | 19.559 | 16.453 | 1.157× | BH 0.680× | AN 3.162× | 17 / 0 / 7 |
| 512 | Prior | 1 | 97.115 | 80.588 | 1.016× | CJ 0.665× | AN 4.009× | 13 / 0 / 11 |
| 512 | Prior | 2 | 92.408 | 75.985 | 0.993× | CJ 0.722× | AN 3.919× | 12 / 0 / 12 |
| 512 | Best of three | 1 | 60.523 | 80.588 | 0.689× | BH 0.283× | AN 2.181× | 3 / 0 / 21 |
| 512 | Best of three | 2 | 54.687 | 75.985 | 0.698× | BH 0.296× | AN 2.147× | 2 / 0 / 22 |
| 1,024 | Prior | 1 | 111.513 | 106.857 | 0.967× | CJ 0.660× | AN 4.157× | 10 / 0 / 14 |
| 1,024 | Prior | 2 | 109.837 | 106.876 | 0.997× | BD 0.524× | AN 4.250× | 11 / 0 / 13 |
| 1,024 | Best of three | 1 | 64.766 | 106.857 | 0.620× | BH 0.226× | AN 1.424× | 2 / 0 / 22 |
| 1,024 | Best of three | 2 | 63.636 | 106.876 | 0.567× | BH 0.227× | AN 1.495× | 2 / 0 / 22 |
| All | Prior | 1 | 234.056 | 205.769 | 1.203× | CJ 0.660× | AN 4.157× | 68 / 0 / 28 |
| All | Prior | 2 | 227.481 | 200.718 | 1.190× | BD 0.524× | AN 4.250× | 68 / 0 / 28 |
| All | Best of three | 1 | 146.662 | 205.769 | 0.921× | BH 0.226× | AN 3.088× | 37 / 0 / 59 |
| All | Best of three | 2 | 139.258 | 200.718 | 0.891× | BH 0.227× | AN 3.162× | 32 / 0 / 64 |

## Selection and all timings

Rows follow the first known pass. Values are sums of seven-observation job medians in milliseconds. Both pass orders cover the same data. Reversing the order is a check on timing stability. It does not produce new workloads.

| Method | Known 1 | Known 2 | Separate 1 | Separate 2 |
| --- | ---: | ---: | ---: | ---: |
| [G](solvers/scan_G.go) | 59.299 | 56.611 | 205.769 | 200.718 |
| [BW](solvers/scan_BW.go) | 60.336 | 58.432 | 183.494 | 178.638 |
| [R](solvers/scan_R.go) | 64.273 | 61.193 | 177.652 | 171.875 |
| [CR](solvers/scan_CR.go) | 64.806 | 62.494 | 182.999 | 180.060 |
| [BD](solvers/scan_BD.go) | 65.711 | 63.347 | 229.708 | 223.526 |
| [BO](solvers/scan_BO.go) | 66.442 | 63.867 | 243.838 | 237.309 |
| [V](solvers/scan_V.go) | 67.222 | 65.219 | 236.777 | 230.673 |
| [AS](solvers/scan_AS.go) | 67.896 | 65.295 | 232.332 | 226.269 |
| [BH](solvers/scan_BH.go) | 68.357 | 65.592 | 170.624 | 165.112 |
| [AA](solvers/scan_AA.go) | 68.459 | 64.496 | 170.255 | 166.686 |
| [BJ](solvers/scan_BJ.go) | 70.208 | 68.119 | 225.806 | 217.611 |
| [BP](solvers/scan_BP.go) | 70.894 | 67.845 | 205.048 | 200.315 |
| [BT](solvers/scan_BT.go) | 70.947 | 68.823 | 247.380 | 243.251 |
| [AE](solvers/scan_AE.go) | 71.282 | 67.855 | 252.507 | 245.624 |
| [AY](solvers/scan_AY.go) | 71.323 | 67.992 | 211.985 | 206.975 |
| [Prior](../solvers/match_BY.go) | 71.358 | 70.109 | 234.056 | 227.481 |
| [BU](solvers/scan_BU.go) | 73.813 | 69.737 | 219.607 | 209.248 |
| [CO](solvers/scan_CO.go) | 76.849 | 73.398 | 296.506 | 288.242 |
| [AN](solvers/scan_AN.go) | 76.913 | 73.972 | 257.751 | 251.246 |
| [Pairs](../solvers/match_AE.go) | 77.978 | 76.176 | 196.567 | 188.656 |
| [D](solvers/scan_D.go) | 80.832 | 76.914 | 274.234 | 265.492 |
| [CJ](solvers/scan_CJ.go) | 81.337 | 78.606 | 264.740 | 258.925 |
| [BQ](solvers/scan_BQ.go) | 81.508 | 78.535 | 295.543 | 287.450 |
| [AM](solvers/scan_AM.go) | 87.344 | 83.469 | 234.832 | 226.808 |
| [CI](solvers/scan_CI.go) | 88.486 | 84.318 | 282.132 | 270.367 |
| [BY](solvers/scan_BY.go) | 101.334 | 95.582 | 252.298 | 241.680 |
| [Trie](../solvers/match_BH.go) | 101.791 | 95.883 | 152.926 | 146.535 |

In separate pass 1, the quickest other new proposal was AA. Its total time divided by the time for G was 0.827×.

In separate pass 2, the quickest other new proposal was BH. Its total time divided by the time for G was 0.823×.

## Checks and reproduction

The first failures and exclusions were none. Eligibility checks covered 1,259 boundary and compatibility cases plus 268 timed inputs. The harness verified 101,304 timed answers outside the clock against Python byte membership. All setup inside each search and the full returned matrix are included. Go 1.27.5 ran with one logical processor on one Apple Silicon Mac.

In a trusted checkout with local Git history, verify the data and tables with Python 3.10 or later. The final three commands rebuild the program and collect fresh samples.

~~~sh
python3 -IBS -bb audit.py verify
work=$(mktemp -d)
python3 -IBS -bb build.py "$work/search"
python3 -IBS -bb compare.py "$work/search" --dest "$work/times"
~~~
