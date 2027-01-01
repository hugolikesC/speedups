# Printing matching term numbers directly

[Plan](PLAN.md) · [Runner](measure.py) · [Encoders](solvers) · [Raw times](measurements) · [Check](audit.py)

The quickest proposal on the 72 initial tasks in pass one was [AY](solvers/append_AY.go). It visits only set bits, groups nearby line numbers by their hundreds and writes the last two digits from a short string. The original approach collects integers for all documents first. The simpler direct approach uses the Go standard library to append each number.

The same choice cleared the 1.10× rule on both other groups against both controls. On all 100 public-file jobs combined, the advantage over the simpler direct encoder was less than 0.1 millisecond per pass. Program launch and file handling can easily obscure a difference that small. This comparison starts with a bitmap and ends with a complete JSON byte slice.

## Results by group

Initial uses 72 generated search results. Transfer uses 100 results for project files. Stress uses 48 rows per case, six term counts from 16 to 4,096, and four densities from completely empty to completely full. JSON means collecting integers and calling encoding/json. Standard uses strconv.AppendUint directly. The ratio divides the sum of control medians by the sum of AY medians. Median and minimum are individual ratios. Wins favor AY.

| Group | Control | Pass | Ratio | Median | Minimum | Wins / ties / losses |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| initial | JSON | 1 | 8.130× | 7.999× | 1.002× | 72 / 0 / 0 |
| initial | JSON | 2 | 7.561× | 6.572× | 2.994× | 72 / 0 / 0 |
| initial | Standard | 1 | 2.394× | 1.992× | 0.183× | 66 / 4 / 2 |
| initial | Standard | 2 | 2.413× | 1.821× | 0.749× | 62 / 6 / 4 |
| transfer | JSON | 1 | 6.496× | 6.020× | 2.275× | 100 / 0 / 0 |
| transfer | JSON | 2 | 6.392× | 6.546× | 2.746× | 100 / 0 / 0 |
| transfer | Standard | 1 | 1.763× | 1.624× | 0.832× | 90 / 5 / 5 |
| transfer | Standard | 2 | 1.776× | 1.596× | 0.859× | 90 / 5 / 5 |
| stress | JSON | 1 | 7.125× | 7.132× | 2.311× | 24 / 0 / 0 |
| stress | JSON | 2 | 6.824× | 6.834× | 2.593× | 24 / 0 / 0 |
| stress | Standard | 1 | 2.788× | 2.573× | 0.995× | 22 / 1 / 1 |
| stress | Standard | 2 | 2.715× | 2.507× | 1.202× | 24 / 0 / 0 |

## Time for each group in milliseconds

Each entry is a sum of job medians. Each median uses seven shuffled blocks. The order is the ranking on the first initial pass. The second pass reverses the timing order. The transfer and stress columns played no role in selection.

| Method | Initial 1 | Initial 2 | Transfer 1 | Transfer 2 | Stress 1 | Stress 2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [AY](solvers/append_AY.go) | 0.24987 | 0.25455 | 0.08129 | 0.07930 | 1.08629 | 1.13233 |
| [R](solvers/append_R.go) | 0.25442 | 0.26796 | 0.08670 | 0.08659 | 1.08221 | 1.15621 |
| [AN](solvers/append_AN.go) | 0.26159 | 0.27996 | 0.09742 | 0.09896 | 0.85771 | 0.89554 |
| [CI](solvers/append_CI.go) | 0.26429 | 0.27625 | 0.08971 | 0.08963 | 1.00638 | 1.02046 |
| [D](solvers/append_D.go) | 0.26621 | 0.28755 | 0.09413 | 0.09209 | 1.25217 | 1.23821 |
| [AE](solvers/append_AE.go) | 0.26796 | 0.28425 | 0.09325 | 0.09201 | 1.22817 | 1.27337 |
| [BT](solvers/append_BT.go) | 0.26963 | 0.32496 | 0.09638 | 0.09838 | 1.01317 | 1.03975 |
| [BY](solvers/append_BY.go) | 0.27046 | 0.27704 | 0.09596 | 0.09280 | 0.98892 | 1.00417 |
| [AM](solvers/append_AM.go) | 0.27213 | 0.27334 | 0.09088 | 0.08892 | 1.15371 | 1.24125 |
| [CO](solvers/append_CO.go) | 0.27342 | 0.30188 | 0.09063 | 0.08925 | 1.18575 | 1.22667 |
| [BQ](solvers/append_BQ.go) | 0.28108 | 0.28937 | 0.09096 | 0.09163 | 0.90771 | 0.89438 |
| [CR](solvers/append_CR.go) | 0.28234 | 0.28841 | 0.10300 | 0.10279 | 1.01662 | 1.00229 |
| [BU](solvers/append_BU.go) | 0.28475 | 0.28642 | 0.11354 | 0.11083 | 0.92117 | 0.96508 |
| [BD](solvers/append_BD.go) | 0.28658 | 0.29521 | 0.08605 | 0.08384 | 1.20033 | 1.24466 |
| [BP](solvers/append_BP.go) | 0.29275 | 0.29721 | 0.08296 | 0.08376 | 1.28121 | 1.36629 |
| [AS](solvers/append_AS.go) | 0.29366 | 0.31971 | 0.10004 | 0.09863 | 0.90725 | 0.91963 |
| [G](solvers/append_G.go) | 0.29758 | 0.31795 | 0.10283 | 0.10167 | 1.19350 | 1.16963 |
| [BO](solvers/append_BO.go) | 0.31192 | 0.33696 | 0.10450 | 0.10354 | 0.87671 | 0.94904 |
| [BJ](solvers/append_BJ.go) | 0.31284 | 0.31192 | 0.09846 | 0.10080 | 1.28279 | 1.33008 |
| [AA](solvers/append_AA.go) | 0.31838 | 0.33463 | 0.09933 | 0.09622 | 1.49250 | 1.45696 |
| [BH](solvers/append_BH.go) | 0.33100 | 0.35025 | 0.09113 | 0.09272 | 1.32654 | 1.41546 |
| [V](solvers/append_V.go) | 0.33437 | 0.34950 | 0.09405 | 0.09484 | 1.10759 | 1.12071 |
| [BW](solvers/append_BW.go) | 0.35154 | 0.36476 | 0.10176 | 0.10109 | 1.36946 | 1.52134 |
| [CJ](solvers/append_CJ.go) | 0.36096 | 0.39850 | 0.09817 | 0.09604 | 1.34775 | 1.40083 |
| [Standard](solvers/bench.go) | 0.59816 | 0.61421 | 0.14334 | 0.14084 | 3.02879 | 3.07442 |
| [JSON](solvers/bench.go) | 2.03151 | 1.92471 | 0.52809 | 0.50691 | 7.74037 | 7.72704 |

## Checks

All direct encoders passed 4,096 rows at three buffer settings and all methods passed the 196 complete jobs. All 71,344 timed outputs matched the independent Python bytes. Times include creating the result, separators and final newline. They exclude the search and any system writes. Timings used Go 1.27.5 on one Apple Silicon Mac with one logical processor. Results on these job sets need not generalise.

From this directory in a trusted checkout with history, use Python 3.10 or later. The first command verifies the stored study. The remaining commands collect new timings.

~~~sh
python3 -IBS -bb audit.py verify
work=$(mktemp -d)
CGO_ENABLED=0 go build -trimpath -buildvcs=false -o "$work/output" solvers/*.go
python3 -IBS -bb measure.py "$work/output" --dest "$work/new"
~~~
