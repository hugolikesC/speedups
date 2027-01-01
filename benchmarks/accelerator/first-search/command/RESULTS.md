# How long does one search take from launch to exit?

[Plan](PLAN.md) · [In-memory comparison](../RESULTS.md) · [Launch records](measurements) · [Audit](audit.py)

With 1,024 terms, the faster repeated search for each job took 7.17× to 9.74× as long as speedfind across the two passes. All four jobs used the same term list on different collections. Against the fastest of the three other multi-pattern programs per job, speedfind never reached 1.10× in both passes at any size.

## What the clock includes

Each launch opened the term list and documents, prepared the matcher and returned JSON listing the matching term line numbers for each document. Timing included collecting the output and waiting for exit. The runner then compared every output byte with the expected answer from Python byte membership. Installation, test file creation and verification were outside the clock. The operating system could cache files. No program reused a search index.

The study reused 100 known jobs across 243 project files on one Apple Silicon Mac. Each pass ran five shuffled blocks per job with all six programs in each block. The second pass reversed job and program order. That gives 6,000 launches. These measurements do not predict results on unseen collections.

## Six programs

Five Go programs shared a front end and ran with GOMAXPROCS set to 1. The Rust program used the same input and output format.

| Program | Matching method |
| --- | --- |
| speedfind | BY byte-pair filter with fallback, selected in the earlier study |
| direct | Repeated Go byte search, files first |
| outside | Repeated Go byte search, terms first |
| trie | BH, second in the earlier selection |
| pairs | AE, third in the earlier selection |
| ac-control | Rust aho-corasick with overlapping matches, stopping once all terms are found |

## Two comparisons per size

For each job in each pass, take the median of five launches per program. The repeated search comparison takes the lower median of direct and outside. The multi-pattern comparison takes the lowest median of trie, pairs and ac-control. Both choices use hindsight and may select different programs for different jobs.

Divide the sum of control medians by the sum for speedfind. Above one favors speedfind. The plan requires at least 1.10× in each pass for the same size and control.

| Terms | Jobs per pass | Control | Pass 1 | Pass 2 | Meets rule |
| ---: | ---: | --- | ---: | ---: | --- |
| 1 | 24 | Faster repeated search | 0.975× | 0.970× | No |
| 1 | 24 | Fastest other multi-pattern | 0.918× | 0.914× | No |
| 8 | 24 | Faster repeated search | 0.869× | 0.981× | No |
| 8 | 24 | Fastest other multi-pattern | 0.815× | 0.907× | No |
| 64 | 24 | Faster repeated search | 1.507× | 1.561× | Yes |
| 64 | 24 | Fastest other multi-pattern | 0.882× | 0.942× | No |
| 192 | 24 | Faster repeated search | 2.641× | 2.753× | Yes |
| 192 | 24 | Fastest other multi-pattern | 0.974× | 0.985× | No |
| 1,024 | 4 | Faster repeated search | 9.745× | 7.166× | Yes |
| 1,024 | 4 | Fastest other multi-pattern | 1.051× | 0.907× | No |

## All comparisons

Times are sums of per-job medians in milliseconds. Median and minimum refer to individual job ratios. Wins, ties and losses count jobs from speedfind’s perspective.

| Terms | Pass | Control | Control ms | speedfind ms | Ratio | Median | Minimum | Wins / ties / losses |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 | Faster repeated search | 281.454 | 288.666 | 0.975× | 0.965× | 0.714× | 8 / 0 / 16 |
| 1 | 2 | Faster repeated search | 267.442 | 275.754 | 0.970× | 0.984× | 0.804× | 9 / 0 / 15 |
| 1 | 1 | Fastest other multi-pattern | 265.013 | 288.666 | 0.918× | 0.928× | 0.724× | 5 / 0 / 19 |
| 1 | 2 | Fastest other multi-pattern | 252.049 | 275.754 | 0.914× | 0.941× | 0.752× | 3 / 0 / 21 |
| 1 | 1 | direct | 302.233 | 288.666 | 1.047× | 0.976× | 0.742× | 10 / 0 / 14 |
| 1 | 2 | direct | 272.742 | 275.754 | 0.989× | 0.994× | 0.804× | 10 / 0 / 14 |
| 1 | 1 | outside | 295.006 | 288.666 | 1.022× | 1.021× | 0.714× | 15 / 0 / 9 |
| 1 | 2 | outside | 282.044 | 275.754 | 1.023× | 1.006× | 0.857× | 15 / 0 / 9 |
| 1 | 1 | trie | 293.729 | 288.666 | 1.018× | 1.009× | 0.772× | 12 / 0 / 12 |
| 1 | 2 | trie | 279.596 | 275.754 | 1.014× | 1.000× | 0.854× | 12 / 0 / 12 |
| 1 | 1 | pairs | 292.494 | 288.666 | 1.013× | 1.002× | 0.759× | 12 / 0 / 12 |
| 1 | 2 | pairs | 270.473 | 275.754 | 0.981× | 0.988× | 0.752× | 11 / 0 / 13 |
| 1 | 1 | ac-control | 273.744 | 288.666 | 0.948× | 0.947× | 0.724× | 7 / 0 / 17 |
| 1 | 2 | ac-control | 258.451 | 275.754 | 0.937× | 0.943× | 0.767× | 6 / 0 / 18 |
| 8 | 1 | Faster repeated search | 305.878 | 351.919 | 0.869× | 0.953× | 0.376× | 7 / 0 / 17 |
| 8 | 2 | Faster repeated search | 314.013 | 320.249 | 0.981× | 0.991× | 0.788× | 9 / 0 / 15 |
| 8 | 1 | Fastest other multi-pattern | 286.896 | 351.919 | 0.815× | 0.909× | 0.391× | 1 / 0 / 23 |
| 8 | 2 | Fastest other multi-pattern | 290.395 | 320.249 | 0.907× | 0.927× | 0.708× | 4 / 0 / 20 |
| 8 | 1 | direct | 319.660 | 351.919 | 0.908× | 1.006× | 0.376× | 13 / 0 / 11 |
| 8 | 2 | direct | 327.084 | 320.249 | 1.021× | 0.996× | 0.788× | 11 / 0 / 13 |
| 8 | 1 | outside | 326.383 | 351.919 | 0.927× | 0.975× | 0.608× | 9 / 0 / 15 |
| 8 | 2 | outside | 323.590 | 320.249 | 1.010× | 1.012× | 0.792× | 15 / 0 / 9 |
| 8 | 1 | trie | 333.337 | 351.919 | 0.947× | 0.972× | 0.723× | 9 / 0 / 15 |
| 8 | 2 | trie | 321.859 | 320.249 | 1.005× | 0.997× | 0.858× | 12 / 0 / 12 |
| 8 | 1 | pairs | 311.548 | 351.919 | 0.885× | 0.990× | 0.485× | 10 / 0 / 14 |
| 8 | 2 | pairs | 322.906 | 320.249 | 1.008× | 1.005× | 0.774× | 13 / 0 / 11 |
| 8 | 1 | ac-control | 293.452 | 351.919 | 0.834× | 0.915× | 0.391× | 3 / 0 / 21 |
| 8 | 2 | ac-control | 302.529 | 320.249 | 0.945× | 0.941× | 0.708× | 6 / 0 / 18 |
| 64 | 1 | Faster repeated search | 495.509 | 328.842 | 1.507× | 1.625× | 0.686× | 23 / 0 / 1 |
| 64 | 2 | Faster repeated search | 450.345 | 288.461 | 1.561× | 1.658× | 0.830× | 23 / 0 / 1 |
| 64 | 1 | Fastest other multi-pattern | 290.087 | 328.842 | 0.882× | 0.926× | 0.681× | 2 / 0 / 22 |
| 64 | 2 | Fastest other multi-pattern | 271.830 | 288.461 | 0.942× | 0.960× | 0.577× | 9 / 0 / 15 |
| 64 | 1 | direct | 513.865 | 328.842 | 1.563× | 1.642× | 0.686× | 23 / 0 / 1 |
| 64 | 2 | direct | 455.688 | 288.461 | 1.580× | 1.658× | 0.914× | 23 / 0 / 1 |
| 64 | 1 | outside | 514.220 | 328.842 | 1.564× | 1.677× | 0.751× | 23 / 0 / 1 |
| 64 | 2 | outside | 474.563 | 288.461 | 1.645× | 1.726× | 0.830× | 23 / 0 / 1 |
| 64 | 1 | trie | 334.014 | 328.842 | 1.016× | 1.014× | 0.681× | 14 / 0 / 10 |
| 64 | 2 | trie | 286.247 | 288.461 | 0.992× | 1.024× | 0.577× | 15 / 0 / 9 |
| 64 | 1 | pairs | 332.466 | 328.842 | 1.011× | 0.975× | 0.781× | 7 / 0 / 17 |
| 64 | 2 | pairs | 288.463 | 288.461 | 1.000× | 1.004× | 0.736× | 13 / 0 / 11 |
| 64 | 1 | ac-control | 317.853 | 328.842 | 0.967× | 0.979× | 0.743× | 9 / 0 / 15 |
| 64 | 2 | ac-control | 287.836 | 288.461 | 0.998× | 1.015× | 0.867× | 14 / 0 / 10 |
| 192 | 1 | Faster repeated search | 831.232 | 314.794 | 2.641× | 2.936× | 0.994× | 23 / 0 / 1 |
| 192 | 2 | Faster repeated search | 848.327 | 308.196 | 2.753× | 2.776× | 1.355× | 24 / 0 / 0 |
| 192 | 1 | Fastest other multi-pattern | 306.693 | 314.794 | 0.974× | 1.000× | 0.746× | 12 / 0 / 12 |
| 192 | 2 | Fastest other multi-pattern | 303.576 | 308.196 | 0.985× | 0.974× | 0.902× | 10 / 0 / 14 |
| 192 | 1 | direct | 834.061 | 314.794 | 2.650× | 2.936× | 1.012× | 24 / 0 / 0 |
| 192 | 2 | direct | 848.997 | 308.196 | 2.755× | 2.776× | 1.400× | 24 / 0 / 0 |
| 192 | 1 | outside | 925.526 | 314.794 | 2.940× | 3.192× | 0.994× | 23 / 0 / 1 |
| 192 | 2 | outside | 925.938 | 308.196 | 3.004× | 2.981× | 1.355× | 24 / 0 / 0 |
| 192 | 1 | trie | 328.668 | 314.794 | 1.044× | 1.062× | 0.746× | 18 / 0 / 6 |
| 192 | 2 | trie | 332.276 | 308.196 | 1.078× | 1.079× | 0.977× | 18 / 0 / 6 |
| 192 | 1 | pairs | 315.444 | 314.794 | 1.002× | 1.009× | 0.810× | 13 / 0 / 11 |
| 192 | 2 | pairs | 307.150 | 308.196 | 0.997× | 1.002× | 0.902× | 12 / 0 / 12 |
| 192 | 1 | ac-control | 347.983 | 314.794 | 1.105× | 1.071× | 0.811× | 21 / 0 / 3 |
| 192 | 2 | ac-control | 343.569 | 308.196 | 1.115× | 1.086× | 0.954× | 20 / 0 / 4 |
| 1,024 | 1 | Faster repeated search | 560.008 | 57.468 | 9.745× | 8.416× | 3.432× | 4 / 0 / 0 |
| 1,024 | 2 | Faster repeated search | 509.171 | 71.056 | 7.166× | 6.418× | 3.169× | 4 / 0 / 0 |
| 1,024 | 1 | Fastest other multi-pattern | 60.389 | 57.468 | 1.051× | 1.056× | 1.021× | 4 / 0 / 0 |
| 1,024 | 2 | Fastest other multi-pattern | 64.420 | 71.056 | 0.907× | 1.009× | 0.605× | 2 / 0 / 2 |
| 1,024 | 1 | direct | 560.008 | 57.468 | 9.745× | 8.416× | 3.432× | 4 / 0 / 0 |
| 1,024 | 2 | direct | 509.171 | 71.056 | 7.166× | 6.418× | 3.169× | 4 / 0 / 0 |
| 1,024 | 1 | outside | 635.607 | 57.468 | 11.060× | 10.023× | 3.852× | 4 / 0 / 0 |
| 1,024 | 2 | outside | 589.321 | 71.056 | 8.294× | 7.271× | 3.457× | 4 / 0 / 0 |
| 1,024 | 1 | trie | 69.853 | 57.468 | 1.216× | 1.151× | 1.070× | 4 / 0 / 0 |
| 1,024 | 2 | trie | 67.755 | 71.056 | 0.954× | 1.047× | 0.700× | 2 / 0 / 2 |
| 1,024 | 1 | pairs | 77.063 | 57.468 | 1.341× | 1.350× | 1.085× | 4 / 0 / 0 |
| 1,024 | 2 | pairs | 65.993 | 71.056 | 0.929× | 1.021× | 0.605× | 2 / 0 / 2 |
| 1,024 | 1 | ac-control | 63.961 | 57.468 | 1.113× | 1.061× | 1.021× | 4 / 0 / 0 |
| 1,024 | 2 | ac-control | 67.663 | 71.056 | 0.952× | 1.044× | 0.680× | 2 / 0 / 2 |

## Reproduce

Run from this directory with Python 3.10 or later in a full checkout with Git history. Verification reconstructs the inputs, checks the recorded job identities and timing structure and compares the rebuilt report byte for byte. It launches no search programs.

~~~sh
python3 -IBS -bb audit.py verify
python3 -IBS -bb audit.py report
~~~

For new measurements, use Go and Rust with Cargo. The commands build all six programs, test the command and matcher, then record two passes in a fresh directory.

~~~sh
work=$(mktemp -d)
python3 -IBS -bb build.py "$work/bin"
go test .
python3 -IBS -bb check.py
python3 -IBS -bb measure.py "$work/bin" "$work/times"
~~~
