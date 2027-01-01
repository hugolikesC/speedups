# A first-call choice between three literal search methods

[Plan](PLAN.md) · [Decision rules](solvers) · [Folders](transfer) · [Observations](measurements) · [Audit](audit.py)

Across the 96 new jobs, the original Speedfind search took **1.499× and 1.501× as long** as choosing and running a matcher. The fastest fixed matcher in aggregate, the trie, took 1.054× and 1.057× as long. The new choice cleared the 1.10× rule against the original at 64, 256 and 1,024 terms. It did not clear that rule against the fastest fixed matcher at any size or on the whole set. These times include preparing each search from raw bytes already in memory. They exclude file reads and program launch.

The selected [BY rule](solvers/choose_BY.go) inspects up to 64 term lengths, final pairs and initial bytes. It can choose a strided filter, a trie or a two-byte filter. This is a decision rule. The original matcher also had the code BY in a [different study](../RESULTS.md). The simpler rule picks the trie from 256 terms and uses strides below that. At 256 terms the simple rule spent 17.6% and 18.0% more time than the selection. Always using strides at that size was quicker still.

## Observed times including the decision

Each entry is the sum of 24 per-job medians in milliseconds, or 96 for the total. Each median uses seven blocks. The second pass reversed job and method order. All six alternatives had to match 1,259 checks and all 96 jobs. Python byte membership gave the reference answers. All 8,064 timed results were checked again after timing.

| Terms | Pass | Choice | Stride | Trie | Pairs | Simple | Original |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 1 | 0.214 | 0.214 | 0.217 | 0.218 | 0.214 | 0.217 |
| 8 | 2 | 0.215 | 0.215 | 0.219 | 0.218 | 0.215 | 0.219 |
| 64 | 1 | 7.622 | 7.583 | 11.607 | 10.391 | 7.585 | 10.051 |
| 64 | 2 | 7.693 | 7.706 | 11.827 | 10.523 | 7.673 | 10.212 |
| 256 | 1 | 39.870 | 37.931 | 47.039 | 60.279 | 46.894 | 46.504 |
| 256 | 2 | 40.291 | 38.378 | 47.708 | 60.948 | 47.534 | 47.007 |
| 1,024 | 1 | 154.753 | 229.291 | 154.486 | 205.888 | 154.876 | 246.714 |
| 1,024 | 2 | 155.330 | 230.663 | 155.321 | 207.211 | 155.170 | 248.134 |
| All | 1 | 202.458 | 275.019 | 213.350 | 276.777 | 209.568 | 303.486 |
| All | 2 | 203.528 | 276.961 | 215.075 | 278.901 | 210.592 | 305.571 |

## Reversals

Above one favors the selected BY rule. Ratio divides summed medians, while median and minimum describe individual jobs. Best fixed uses one matcher per group and pass. Hindsight uses the lowest fixed time on each input. It is not a selectable implementation.

| Terms | Pass | Control | Ratio | Median | Minimum | Wins / ties / losses |
| ---: | ---: | --- | ---: | ---: | ---: | --- |
| 8 | 1 | Original | 1.018× | 1.021× | 0.977× | 20 / 2 / 2 |
| 8 | 1 | Best fixed (Stride) | 1.001× | 1.000× | 0.954× | 8 / 11 / 5 |
| 8 | 1 | Simple | 1.000× | 1.000× | 0.977× | 6 / 11 / 7 |
| 8 | 1 | Hindsight | 1.000× | 1.000× | 0.954× | 5 / 13 / 6 |
| 8 | 2 | Original | 1.020× | 1.024× | 0.964× | 18 / 3 / 3 |
| 8 | 2 | Best fixed (Stride) | 0.999× | 1.000× | 0.941× | 6 / 7 / 11 |
| 8 | 2 | Simple | 0.999× | 1.000× | 0.941× | 5 / 5 / 14 |
| 8 | 2 | Hindsight | 0.997× | 0.998× | 0.941× | 4 / 5 / 15 |
| 64 | 1 | Original | 1.319× | 1.428× | 0.446× | 22 / 0 / 2 |
| 64 | 1 | Best fixed (Stride) | 0.995× | 0.994× | 0.939× | 5 / 0 / 19 |
| 64 | 1 | Simple | 0.995× | 0.996× | 0.931× | 8 / 0 / 16 |
| 64 | 1 | Hindsight | 0.927× | 0.992× | 0.329× | 3 / 0 / 21 |
| 64 | 2 | Original | 1.327× | 1.442× | 0.467× | 22 / 0 / 2 |
| 64 | 2 | Best fixed (Stride) | 1.002× | 1.000× | 0.965× | 12 / 0 / 12 |
| 64 | 2 | Simple | 0.997× | 0.997× | 0.957× | 5 / 0 / 19 |
| 64 | 2 | Hindsight | 0.935× | 0.999× | 0.271× | 11 / 0 / 13 |
| 256 | 1 | Original | 1.166× | 1.162× | 0.407× | 17 / 0 / 7 |
| 256 | 1 | Best fixed (Stride) | 0.951× | 0.998× | 0.601× | 9 / 0 / 15 |
| 256 | 1 | Simple | 1.176× | 1.005× | 0.485× | 13 / 0 / 11 |
| 256 | 1 | Hindsight | 0.841× | 0.995× | 0.486× | 8 / 0 / 16 |
| 256 | 2 | Original | 1.167× | 1.159× | 0.408× | 17 / 0 / 7 |
| 256 | 2 | Best fixed (Stride) | 0.953× | 0.999× | 0.599× | 12 / 0 / 12 |
| 256 | 2 | Simple | 1.180× | 1.009× | 0.496× | 15 / 0 / 9 |
| 256 | 2 | Hindsight | 0.841× | 0.980× | 0.490× | 6 / 0 / 18 |
| 1,024 | 1 | Original | 1.594× | 1.782× | 0.758× | 22 / 0 / 2 |
| 1,024 | 1 | Best fixed (Trie) | 0.998× | 1.000× | 0.982× | 11 / 0 / 13 |
| 1,024 | 1 | Simple | 1.001× | 1.000× | 0.979× | 11 / 0 / 13 |
| 1,024 | 1 | Hindsight | 0.995× | 0.999× | 0.897× | 11 / 0 / 13 |
| 1,024 | 2 | Original | 1.597× | 1.766× | 0.753× | 21 / 0 / 3 |
| 1,024 | 2 | Best fixed (Trie) | 1.000× | 0.998× | 0.983× | 11 / 0 / 13 |
| 1,024 | 2 | Simple | 0.999× | 1.000× | 0.969× | 11 / 0 / 13 |
| 1,024 | 2 | Hindsight | 0.995× | 0.998× | 0.870× | 10 / 0 / 14 |
| All | 1 | Original | 1.499× | 1.217× | 0.407× | 81 / 2 / 13 |
| All | 1 | Best fixed (Trie) | 1.054× | 1.017× | 0.329× | 68 / 2 / 26 |
| All | 1 | Simple | 1.035× | 1.000× | 0.485× | 38 / 11 / 47 |
| All | 1 | Hindsight | 0.962× | 0.997× | 0.329× | 27 / 13 / 56 |
| All | 2 | Original | 1.501× | 1.221× | 0.408× | 78 / 3 / 15 |
| All | 2 | Best fixed (Trie) | 1.057× | 1.016× | 0.271× | 63 / 2 / 31 |
| All | 2 | Simple | 1.035× | 0.999× | 0.496× | 36 / 5 / 55 |
| All | 2 | Hindsight | 0.962× | 0.997× | 0.271× | 31 / 5 / 60 |

## Selection on the 268 earlier tasks

We added the median cost of each choice to the [recorded search time](../further/RESULTS.md) for its chosen method. These are estimates in milliseconds, ordered by pass one. Decision time is included in each estimate and shown again in microseconds for all 268 jobs. A clock reading shorter than a tick could be zero. All choices were deterministic and preserved inputs. The very close estimates for the top rules give little reason to prefer one without a separate test. The sums for an ideal choice with hindsight and no decision cost were 195.944 and 188.713 ms.

| Rule | Estimate 1 ms | Estimate 2 ms | Decisions 1 µs | Decisions 2 µs | Stride / trie / pairs |
| --- | ---: | ---: | ---: | ---: | --- |
| [BY](solvers/choose_BY.go) | 209.01048 | 200.11591 | 27.747 | 29.413 | 207 / 59 / 2 |
| [AN](solvers/choose_AN.go) | 209.04489 | 200.12645 | 23.194 | 22.703 | 216 / 50 / 2 |
| [D](solvers/choose_D.go) | 209.43765 | 200.81243 | 4.209 | 4.347 | 216 / 52 / 0 |
| [Simple](solvers/bench.go) | 209.43770 | 200.81168 | 4.261 | 3.595 | 216 / 52 / 0 |
| [BH](solvers/choose_BH.go) | 209.50111 | 200.60487 | 87.333 | 89.623 | 210 / 56 / 2 |
| [BD](solvers/choose_BD.go) | 210.26001 | 201.28277 | 24.980 | 25.234 | 212 / 51 / 5 |
| [BO](solvers/choose_BO.go) | 210.73869 | 201.90828 | 60.242 | 61.571 | 210 / 56 / 2 |
| [AS](solvers/choose_AS.go) | 211.14898 | 202.59233 | 33.162 | 33.669 | 209 / 55 / 4 |
| [AA](solvers/choose_AA.go) | 211.14944 | 201.86558 | 42.745 | 42.878 | 187 / 79 / 2 |
| [AE](solvers/choose_AE.go) | 212.30726 | 203.46286 | 45.316 | 45.900 | 208 / 57 / 3 |
| [BJ](solvers/choose_BJ.go) | 213.11023 | 205.04133 | 12.244 | 12.373 | 220 / 43 / 5 |
| [G](solvers/choose_G.go) | 213.38215 | 204.13278 | 35.036 | 35.243 | 218 / 46 / 4 |
| [CJ](solvers/choose_CJ.go) | 213.68919 | 205.78695 | 183.120 | 184.659 | 216 / 46 / 6 |
| [BT](solvers/choose_BT.go) | 215.46811 | 206.52899 | 31.453 | 32.741 | 220 / 46 / 2 |
| [BU](solvers/choose_BU.go) | 216.03676 | 208.21749 | 56.027 | 56.827 | 223 / 45 / 0 |
| [CO](solvers/choose_CO.go) | 219.49979 | 211.48823 | 22.475 | 22.350 | 228 / 40 / 0 |
| [BQ](solvers/choose_BQ.go) | 219.49990 | 209.71428 | 35.371 | 36.413 | 142 / 124 / 2 |
| [BW](solvers/choose_BW.go) | 219.97941 | 213.35769 | 392.704 | 397.401 | 235 / 23 / 10 |
| [CI](solvers/choose_CI.go) | 224.81089 | 216.48115 | 37.775 | 38.194 | 229 / 35 / 4 |
| [R](solvers/choose_R.go) | 225.14632 | 217.87762 | 12.624 | 12.583 | 238 / 26 / 4 |
| [AM](solvers/choose_AM.go) | 227.67021 | 219.99732 | 46.933 | 47.070 | 231 / 34 / 3 |
| [BP](solvers/choose_BP.go) | 232.83330 | 226.22186 | 99.855 | 101.487 | 230 / 35 / 3 |
| [V](solvers/choose_V.go) | 234.49951 | 227.75253 | 20.440 | 20.442 | 243 / 23 / 2 |
| [CR](solvers/choose_CR.go) | 241.88686 | 234.37503 | 69.615 | 71.402 | 244 / 20 / 4 |
| [AY](solvers/choose_AY.go) | 241.91051 | 236.06550 | 98.482 | 97.789 | 245 / 19 / 4 |
| [Trie](solvers/bench.go) | 254.72108 | 242.42225 | 3.969 | 4.009 | 0 / 268 / 0 |
| [Stride](solvers/bench.go) | 265.07274 | 257.33272 | 4.001 | 4.301 | 268 / 0 / 0 |
| [Pairs](solvers/bench.go) | 274.54834 | 264.83588 | 3.882 | 3.515 | 0 / 0 / 268 |

## Reproduce

These inputs are synthetic. The two passes ran on one Apple Silicon Mac with Go 1.27.5 using one logical processor. In a trusted checkout with Git history, the first command uses Python 3.10 or later to verify recorded identities and selection and regenerate this report. The rest collect new measurements and can select a different method.

~~~sh
python3 -IBS -bb audit.py verify
work=$(mktemp -d)
CGO_ENABLED=0 go build -trimpath -buildvcs=false -o "$work/decide" solvers/*.go
python3 -IBS -bb decision.py "$work/decide" "$work/new"
python3 -IBS -bb assemble.py "$work/test" --selection "$work/new"
python3 -IBS -bb folders.py "$work/test" --dest "$work/new"
~~~
