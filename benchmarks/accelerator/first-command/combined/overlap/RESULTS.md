# Recognizing repeated work in one packet

[Plan](PLAN.md) · [All methods](solvers) · [Measurements](measurements) · [Runner](trials.py)

[CI](solvers/repeat_CI.go) had the lowest total time on the initial 144 packets in pass one. On 144 other packets, a Go map took 4.967× and 5.051× as long to find the earliest identical request. This comparison stops before processing the requests. It does not measure the speed of the command or the benefit of skipping any calculation.

The selected algorithm puts lines into buckets by the low byte of their length. It checks the full length and compares short lines byte for byte. For long lines of the same length it builds a tree of positions where bytes differed. Equal inputs always follow the same branches. A leaf is only accepted after checking every byte. A split keeps both distinct lines. Earlier rows are processed first. At most 128 rows leave one high bit available to distinguish leaf indices from branch indices.

Many distinct short lines of the same size can force up to 8,128 comparisons. A long-line tree can be skewed. The input and packet count are bounded. Whitespace differences count as different requests. The grouping data lasts only for the current packet.

## Transfer packets

Each row represents 24 modeled applications. Demand uses the application model, distinct keeps only unique lines and eight cycles the first eight. The timings are means of per-packet medians in nanoseconds, with eleven blocks in each pass. Allocations are measured independently per packet. Each group of three rows uses the same 128-request pool within an application. These frequencies are synthetic.

| Pass | Jobs | Demand model | Unique | Map ns | CI ns | Ratio | Wins / ties / losses | Map allocs | CI allocs |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| 1 | 32 | demand | 20.83 | 1328.21 | 164.88 | 8.056× | 24 / 0 / 0 | 23.83 | 0.00 |
| 1 | 32 | distinct | 32.00 | 1675.29 | 118.21 | 14.172× | 24 / 0 / 0 | 35.00 | 0.00 |
| 1 | 32 | eight | 8.00 | 876.67 | 234.50 | 3.738× | 24 / 0 / 0 | 11.00 | 0.00 |
| 1 | 128 | demand | 54.83 | 4566.04 | 1020.96 | 4.472× | 24 / 0 / 0 | 57.83 | 0.00 |
| 1 | 128 | distinct | 128.00 | 6444.46 | 1000.12 | 6.444× | 24 / 0 / 0 | 131.00 | 0.00 |
| 1 | 128 | eight | 8.00 | 2444.46 | 951.58 | 2.569× | 24 / 0 / 0 | 11.00 | 0.00 |
| 2 | 32 | demand | 20.83 | 1342.12 | 161.62 | 8.304× | 24 / 0 / 0 | 23.83 | 0.00 |
| 2 | 32 | distinct | 32.00 | 1633.62 | 119.88 | 13.628× | 24 / 0 / 0 | 35.00 | 0.00 |
| 2 | 32 | eight | 8.00 | 895.88 | 236.25 | 3.792× | 24 / 0 / 0 | 11.00 | 0.00 |
| 2 | 128 | demand | 54.83 | 4446.17 | 996.50 | 4.462× | 24 / 0 / 0 | 57.83 | 0.00 |
| 2 | 128 | distinct | 128.00 | 6576.50 | 975.75 | 6.740× | 24 / 0 / 0 | 131.00 | 0.00 |
| 2 | 128 | eight | 8.00 | 2496.71 | 953.17 | 2.619× | 24 / 0 / 0 | 11.00 | 0.00 |

## Every method in initial ranking order

All figures below are means over 144 packets. Allocation counts use the transfer group. The comparison checked 1,921 cases per method against exhaustive grouping, followed by 158,400 timed grouping calls on one Apple Silicon Mac. Pass two reversed both orders.

| Method | Initial 1 ns | Initial 2 ns | Transfer 1 ns | Transfer 2 ns | Allocations |
| --- | ---: | ---: | ---: | ---: | ---: |
| [CI](solvers/repeat_CI.go) | 599.29 | 613.23 | 581.71 | 573.86 | 0.00 |
| [CR](solvers/repeat_CR.go) | 613.17 | 627.65 | 589.72 | 588.32 | 0.00 |
| [D](solvers/repeat_D.go) | 615.76 | 627.95 | 594.94 | 584.55 | 0.00 |
| [AM](solvers/repeat_AM.go) | 624.73 | 630.52 | 608.81 | 599.82 | 0.00 |
| [V](solvers/repeat_V.go) | 631.72 | 653.12 | 616.62 | 616.02 | 0.00 |
| [BJ](solvers/repeat_BJ.go) | 632.49 | 635.75 | 601.60 | 596.69 | 0.00 |
| [BQ](solvers/repeat_BQ.go) | 632.56 | 649.69 | 606.86 | 613.74 | 0.00 |
| [BP](solvers/repeat_BP.go) | 660.95 | 668.76 | 641.81 | 640.09 | 0.00 |
| [BY](solvers/repeat_BY.go) | 661.77 | 674.49 | 646.75 | 639.49 | 0.00 |
| [R](solvers/repeat_R.go) | 667.59 | 675.39 | 653.35 | 639.80 | 0.00 |
| [BD](solvers/repeat_BD.go) | 668.15 | 676.90 | 653.94 | 644.12 | 0.00 |
| [BW](solvers/repeat_BW.go) | 670.26 | 684.89 | 658.62 | 649.06 | 0.00 |
| [BO](solvers/repeat_BO.go) | 688.12 | 694.80 | 677.69 | 660.68 | 0.00 |
| [AE](solvers/repeat_AE.go) | 694.47 | 709.80 | 684.39 | 674.24 | 0.00 |
| [AN](solvers/repeat_AN.go) | 698.27 | 715.06 | 670.19 | 670.79 | 0.00 |
| [BU](solvers/repeat_BU.go) | 709.85 | 733.29 | 705.20 | 688.43 | 0.00 |
| [BT](solvers/repeat_BT.go) | 712.69 | 726.03 | 693.03 | 683.75 | 0.00 |
| [AA](solvers/repeat_AA.go) | 713.58 | 726.28 | 694.79 | 685.30 | 0.00 |
| [AY](solvers/repeat_AY.go) | 733.83 | 746.85 | 723.13 | 700.28 | 0.00 |
| [AS](solvers/repeat_AS.go) | 778.10 | 791.12 | 764.27 | 761.64 | 0.00 |
| [G](solvers/repeat_G.go) | 796.05 | 810.82 | 804.15 | 794.62 | 0.00 |
| [CO](solvers/repeat_CO.go) | 825.29 | 833.99 | 805.63 | 803.62 | 0.00 |
| [CJ](solvers/repeat_CJ.go) | 868.40 | 886.05 | 839.76 | 839.75 | 0.00 |
| [BH](solvers/repeat_BH.go) | 888.03 | 910.88 | 887.47 | 879.39 | 0.00 |
| [Map](bench.go) | 2853.88 | 2920.19 | 2889.19 | 2898.50 | 44.94 |

## Repeat the checks

From this folder use Python 3.10 or newer. The first command verifies the stored rows. New timings also need Go. Keep raw results in a fresh directory.

```sh
python3 -IBS -bb audit.py verify
work=$(mktemp -d)
python3 -IBS -bb trials.py build "$work/group"
python3 -IBS -bb trials.py check "$work/group"
for i in 0 1 2
do
  python3 -IBS -bb trials.py record "$work/group" --turn "$i" --dest "$work/group-$i.jsonl"
done
```
