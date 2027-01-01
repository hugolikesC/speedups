# One search across many files in memory

[Plan](PLAN.md) · [Workloads](applications) · [Queries](queries) · [Runner](measure.py) · [Raw timings](measurements) · [Verification](audit.py)

The first pass on 72 generated problems selected [BY](solvers/match_BY.go). We kept that choice for every search on the 243 public files. The two controls use the same standard Go byte search in two different loop orders. For each job we compare with the lower of their two medians, a stronger control than always choosing one order. The clock includes all search preparation and the returned matrix. It starts with the bytes in memory and excludes program startup and file reads.

## Results on the public files

The 58 guides, 71 reports, 78 Python files and 36 Go command files come from the [same published revision](https://github.com/hugolikesC/speedups/tree/3617a70449dcf0868e5043d0a63a3b78ac865327). Each of 24 authored lists supplies searches for one, eight and 64 terms. Combining neighbouring lists gives the 192-term requests. A single common list of 1,024 terms is applied to the four collections separately. These last four jobs share the same query.

| Terms | Jobs per pass | Faster control / chosen, pass 1 | Pass 2 | 1.10× in both |
| ---: | ---: | ---: | ---: | --- |
| 1 | 24 | 0.982× | 0.986× | No |
| 8 | 24 | 0.998× | 0.992× | No |
| 64 | 24 | 20.393× | 21.646× | Yes |
| 192 | 24 | 42.919× | 42.115× | Yes |
| 1,024 | 4 | 85.373× | 87.782× | Yes |

## How BY searches

For small jobs it uses ordinary byte search. For larger batches it estimates which adjacent byte pairs are rare and picks one within each term. It scans for those pairs and checks the full candidate before reporting a match. A successful term can be skipped for the rest of that file. Duplicate terms still get distinct bits. If a file produces too many candidate checks, an Aho–Corasick search handles that file and those still to come.

This is a comparison with repeated ordinary searches. Other multi-pattern methods also avoid checking every term against every file separately. The table of alternatives below shows how much closer those methods can be. The queries were written for this experiment. Different text, short terms or long repeated fragments can change the tradeoff.

## Both controls and individual losses

Times are means of per-job medians in milliseconds. Each median uses seven shuffled blocks. Ratios divide summed control medians by summed candidate medians, except for the median and minimum individual ratios. Wins use the faster control per job. Larger than one favors the selected method. Direct visits files first. Outside visits search terms first.

| Set | Pass | Terms | Control ms | Chosen ms | Direct | Outside | Faster | Median | Minimum | Wins / ties / losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| transfer | 1 | 1 | 0.09284 | 0.09458 | 0.989× | 0.992× | 0.982× | 0.987× | 0.921× | 6 / 0 / 18 |
| transfer | 1 | 8 | 0.83455 | 0.83600 | 1.001× | 1.014× | 0.998× | 0.992× | 0.943× | 8 / 0 / 16 |
| transfer | 1 | 64 | 8.14934 | 0.39962 | 20.633× | 21.292× | 20.393× | 20.495× | 8.173× | 24 / 0 / 0 |
| transfer | 1 | 192 | 21.48739 | 0.50065 | 42.919× | 47.428× | 42.919× | 43.028× | 23.601× | 24 / 0 / 0 |
| transfer | 1 | 1,024 | 111.05110 | 1.30078 | 85.373× | 100.598× | 85.373× | 82.693× | 61.985× | 4 / 0 / 0 |
| transfer | 2 | 1 | 0.08817 | 0.08941 | 0.992× | 0.994× | 0.986× | 0.995× | 0.928× | 6 / 0 / 18 |
| transfer | 2 | 8 | 0.83563 | 0.84196 | 0.999× | 1.013× | 0.992× | 0.992× | 0.912× | 8 / 0 / 16 |
| transfer | 2 | 64 | 7.45688 | 0.34449 | 21.646× | 22.881× | 21.646× | 22.169× | 8.467× | 24 / 0 / 0 |
| transfer | 2 | 192 | 21.75285 | 0.51651 | 42.115× | 46.353× | 42.115× | 41.277× | 23.211× | 24 / 0 / 0 |
| transfer | 2 | 1,024 | 108.63510 | 1.23756 | 87.782× | 102.557× | 87.782× | 85.177× | 64.354× | 4 / 0 / 0 |
| initial | 1 | 8 | 0.00794 | 0.00810 | 0.996× | 1.075× | 0.980× | 0.981× | 0.780× | 5 / 2 / 17 |
| initial | 1 | 64 | 2.33814 | 0.26566 | 8.804× | 9.456× | 8.801× | 6.785× | 1.505× | 24 / 0 / 0 |
| initial | 1 | 192 | 14.13426 | 0.68251 | 20.713× | 23.225× | 20.709× | 15.378× | 3.434× | 24 / 0 / 0 |
| initial | 2 | 8 | 0.00791 | 0.00809 | 0.994× | 0.982× | 0.977× | 0.978× | 0.839× | 5 / 3 / 16 |
| initial | 2 | 64 | 2.28940 | 0.24004 | 9.552× | 10.128× | 9.538× | 7.307× | 1.603× | 24 / 0 / 0 |
| initial | 2 | 192 | 13.57615 | 0.60887 | 22.501× | 24.513× | 22.297× | 17.985× | 3.683× | 24 / 0 / 0 |

## By collection

Each cell gives both passes against the faster control per job.

| Files | 1 term | 8 terms | 64 terms | 192 terms | 1,024 terms |
| --- | ---: | ---: | ---: | ---: | ---: |
| guides | 0.99× / 0.99× | 1.00× / 1.02× | 20.26× / 23.54× | 44.07× / 43.27× | 78.39× / 84.44× |
| reports | 0.98× / 0.99× | 0.99× / 0.99× | 21.09× / 22.25× | 41.68× / 41.41× | 86.99× / 85.91× |
| python | 0.98× / 0.98× | 1.00× / 0.98× | 22.00× / 22.36× | 45.78× / 45.15× | 96.56× / 96.05× |
| commands | 0.99× / 1.00× | 0.99× / 0.97× | 11.07× / 11.82× | 29.10× / 26.47× | 61.99× / 64.35× |

## Selection and alternatives

Each method was checked against 875 test matrices and all 172 workloads. Exclusions were none. All 62,608 timed matrices were checked again. The methods below are ordered by the sum of medians on the first generated set, with ties in [source order](solvers/bench.go). All columns are sums in milliseconds. The closest other proposal on the selection data was [BH](solvers/match_BH.go). The public-file columns did not influence selection.

| Method | Generated 1 | Generated 2 | Public 1 | Public 2 |
| --- | ---: | ---: | ---: | ---: |
| [BY](solvers/match_BY.go) | 22.950 | 20.568 | 49.144 | 47.967 |
| [BH](solvers/match_BH.go) | 23.662 | 21.298 | 76.562 | 74.777 |
| [AE](solvers/match_AE.go) | 23.707 | 22.086 | 53.462 | 51.919 |
| [D](solvers/match_D.go) | 29.686 | 26.353 | 69.050 | 67.794 |
| [CI](solvers/match_CI.go) | 33.680 | 30.850 | 53.962 | 52.866 |
| [BQ](solvers/match_BQ.go) | 34.934 | 32.516 | 56.345 | 55.528 |
| [BP](solvers/match_BP.go) | 35.539 | 31.422 | 137.631 | 133.556 |
| [AY](solvers/match_AY.go) | 36.704 | 33.588 | 97.717 | 95.170 |
| [R](solvers/match_R.go) | 37.152 | 33.272 | 73.969 | 72.820 |
| [V](solvers/match_V.go) | 38.256 | 35.206 | 55.888 | 54.891 |
| [BU](solvers/match_BU.go) | 38.702 | 34.991 | 99.382 | 96.378 |
| [AS](solvers/match_AS.go) | 40.353 | 35.532 | 99.215 | 96.095 |
| [BW](solvers/match_BW.go) | 41.517 | 36.754 | 80.505 | 79.497 |
| [BJ](solvers/match_BJ.go) | 42.187 | 39.317 | 56.851 | 56.217 |
| [G](solvers/match_G.go) | 42.924 | 37.919 | 78.920 | 75.878 |
| [CR](solvers/match_CR.go) | 43.315 | 39.387 | 84.102 | 80.839 |
| [BD](solvers/match_BD.go) | 43.746 | 41.725 | 56.347 | 54.413 |
| [CO](solvers/match_CO.go) | 49.234 | 44.824 | 75.562 | 72.879 |
| [AA](solvers/match_AA.go) | 50.622 | 48.074 | 69.836 | 67.627 |
| [CJ](solvers/match_CJ.go) | 51.345 | 46.535 | 106.973 | 104.218 |
| [AM](solvers/match_AM.go) | 59.517 | 54.616 | 86.750 | 84.978 |
| [AN](solvers/match_AN.go) | 64.797 | 57.526 | 100.174 | 97.744 |
| [BO](solvers/match_BO.go) | 100.956 | 95.430 | 141.140 | 139.619 |
| [BT](solvers/match_BT.go) | 103.556 | 96.541 | 93.286 | 90.766 |
| [Direct](solvers/bench.go) | 395.608 | 384.026 | 1180.116 | 1157.894 |
| [Outside](solvers/bench.go) | 440.932 | 416.736 | 1320.104 | 1294.056 |

## Reproduce

The two passes ran on one Apple Silicon Mac using Go 1.27.5 with one logical processor. The second pass reversed job and method order. The operating system could retain pages in memory. These runs used no persistent search index. The audit reconstructs inputs from local Git history, checks input digests and timing shapes, and rebuilds the tables. To recheck all search results or collect new times, use the Go program as shown below in a trusted full checkout.

~~~sh
python3 -IBS -bb audit.py verify
work=$(mktemp -d)
CGO_ENABLED=0 go build -buildvcs=false -trimpath -o "$work/match" solvers/*.go
python3 -IBS -bb measure.py "$work/match"
python3 -IBS -bb measure.py "$work/match" --dest "$work/times"
~~~
