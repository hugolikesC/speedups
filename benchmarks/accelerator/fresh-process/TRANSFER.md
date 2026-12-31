# Transfer to document queries and stress cases

The [original program](DECISION.md) was already frozen. Both passes ran the same executable and the same per-family Python controls. We changed the application inputs. There were 48 jobs, five fresh processes for each of nine methods and two passes in opposite order, for 4,320 launches. Every child’s output was checked byte for byte.

[Pass one](measurements/extra-1.jsonl) · [Pass two](measurements/extra-2.jsonl) · [Run or verify](external.py)

## Public documentation

The [extractor](corpus/pages.py) reads 3,439 Markdown files at [revision d29225ad](https://github.com/hugolikesC/speedups/tree/d29225ad86235f56f2bc1db361702325cbd80742). They contain 17,260,956 bytes. The directed graph has 3,952 distinct source and destination pairs from simple relative Markdown links. Its parser skips links with spaces and has no general Markdown grammar. The data are real. The questions were designed for this study and are not a trace of reader activity. Reading the repository and preparing the batch are outside the timed command. Each job link explains the construction and any clipping.

## Independent stress examples

Each review examines one of the explicit compiled algorithms. A Python generator creates one example at size parameter 4,096 intended to expose a weak case. The review reflects inspection before launch. Timing a stress case can contradict its prediction. Do not infer workload frequencies from these examples.

## Whole-process comparisons

Each ratio divides the sum of the rival's per-job medians by the sum for A. P scans in Python, F uses the fixed developed Python method, 0 is the direct compiled method. The best fixed rival stays constant within one row. The last two columns compare A with each job’s fastest competing median. Ties are separate from wins.

| Pass | Set | Jobs | P/A | F/A | 0/A | Best fixed/A | Best per job/A | A wins | A ties |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | corpus | 24 | 5.872× | 5.482× | 0.992× | 0 0.992× | 0.892× | 2 | 0 |
| 1 | stress | 24 | 30.740× | 5.406× | 1.688× | 2 0.939× | 0.874× | 4 | 0 |
| 2 | corpus | 24 | 5.203× | 4.950× | 1.038× | 1 0.978× | 0.903× | 1 | 0 |
| 2 | stress | 24 | 22.892× | 4.964× | 1.721× | 2 1.007× | 0.910× | 4 | 0 |

## Individual medians in pass 1

Times are milliseconds. The target column names the reviewed algorithm for a stress job. The ratio uses the fastest rival on that job. See the [method key](native/README.md).

| Set | Family | Job | Target | N | Q | A | 0 | 1 | 2 | 3 | 4 | 5 | P | F | Best | Ratio |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| corpus | rect | [CR](corpus/rect/CR/README.md) | — | 59323 | 1024 | 6.763 | 6.567 | 6.530 | 6.717 | 7.180 | 6.655 | 6.370 | 57.820 | 50.672 |  5 | 0.942× |
| corpus | rect | [V](corpus/rect/V/README.md) | — | 3439 | 1024 | 6.904 | 7.184 | 6.397 | 7.471 | 7.438 | 7.292 | 7.338 | 42.121 | 42.311 |  1 | 0.927× |
| corpus | rect | [AN](corpus/rect/AN/README.md) | — | 3439 | 1024 | 6.227 | 6.078 | 7.272 | 7.889 | 6.402 | 7.102 | 6.351 | 43.344 | 40.573 |  0 | 0.976× |
| corpus | rect | [BH](corpus/rect/BH/README.md) | — | 3439 | 1024 | 7.593 | 8.115 | 9.129 | 7.079 | 8.307 | 9.431 | 8.448 | 42.246 | 44.202 |  2 | 0.932× |
| corpus | rect | [BQ](corpus/rect/BQ/README.md) | — | 45724 | 1024 | 8.577 | 6.886 | 7.567 | 7.946 | 8.011 | 8.124 | 6.120 | 50.565 | 49.623 |  5 | 0.714× |
| corpus | rect | [BY](corpus/rect/BY/README.md) | — | 33349 | 1024 | 8.246 | 6.927 | 8.404 | 9.143 | 7.646 | 7.758 | 8.439 | 48.036 | 47.261 |  0 | 0.840× |
| corpus | text | [CI](corpus/text/CI/README.md) | — | 69571 | 365 | 6.736 | 7.911 | 6.723 | 6.509 | 8.093 | 7.999 | 7.547 | 38.881 | 36.339 |  2 | 0.966× |
| corpus | text | [D](corpus/text/D/README.md) | — | 43718 | 1024 | 8.735 | 7.554 | 8.526 | 8.869 | 8.388 | 8.394 | 8.503 | 37.755 | 39.753 |  0 | 0.865× |
| corpus | text | [AA](corpus/text/AA/README.md) | — | 127805 | 1024 | 10.210 | 6.783 | 10.592 | 9.574 | 10.108 | 9.047 | 7.445 | 39.621 | 37.483 |  0 | 0.664× |
| corpus | text | [AS](corpus/text/AS/README.md) | — | 130615 | 1024 | 6.708 | 5.997 | 6.989 | 6.357 | 7.075 | 7.107 | 6.859 | 33.675 | 35.575 |  0 | 0.894× |
| corpus | text | [BJ](corpus/text/BJ/README.md) | — | 131053 | 1024 | 8.169 | 13.531 | 8.380 | 9.249 | 9.235 | 9.467 | 7.984 | 43.121 | 45.735 |  5 | 0.977× |
| corpus | text | [BT](corpus/text/BT/README.md) | — | 126630 | 880 | 7.881 | 7.896 | 7.670 | 7.729 | 7.788 | 7.996 | 7.639 | 37.657 | 37.685 |  5 | 0.969× |
| corpus | reach | [CJ](corpus/reach/CJ/README.md) | — | 3439 | 1024 | 7.942 | 9.286 | 8.999 | 9.029 | 8.193 | 9.021 | 8.918 | 102.946 | 45.090 |  3 | 1.032× |
| corpus | reach | [G](corpus/reach/G/README.md) | — | 3439 | 1024 | 6.311 | 7.825 | 7.012 | 6.865 | 6.091 | 6.603 | 7.655 | 47.391 | 40.660 |  3 | 0.965× |
| corpus | reach | [AE](corpus/reach/AE/README.md) | — | 3439 | 1024 | 6.642 | 6.319 | 6.076 | 6.105 | 6.623 | 7.147 | 6.574 | 38.568 | 40.416 |  1 | 0.915× |
| corpus | reach | [AY](corpus/reach/AY/README.md) | — | 3439 | 1024 | 5.819 | 6.037 | 5.941 | 6.730 | 5.930 | 5.674 | 5.868 | 36.138 | 36.621 |  4 | 0.975× |
| corpus | reach | [BO](corpus/reach/BO/README.md) | — | 3439 | 1024 | 8.193 | 6.836 | 7.484 | 7.010 | 6.951 | 6.748 | 7.098 | 42.933 | 38.609 |  4 | 0.824× |
| corpus | reach | [BU](corpus/reach/BU/README.md) | — | 3439 | 1024 | 6.129 | 6.183 | 6.314 | 6.078 | 6.043 | 5.822 | 7.081 | 38.196 | 34.848 |  4 | 0.950× |
| corpus | span | [CO](corpus/span/CO/README.md) | — | 52482 | 1024 | 6.577 | 7.559 | 7.905 | 6.721 | 7.484 | 7.118 | 7.678 | 39.227 | 41.175 |  2 | 1.022× |
| corpus | span | [R](corpus/span/R/README.md) | — | 3439 | 1024 | 7.266 | 6.721 | 7.425 | 6.592 | 7.375 | 7.441 | 7.555 | 38.783 | 38.555 |  2 | 0.907× |
| corpus | span | [AM](corpus/span/AM/README.md) | — | 3439 | 1024 | 7.374 | 6.248 | 6.231 | 5.939 | 6.349 | 5.793 | 6.689 | 34.225 | 38.383 |  4 | 0.786× |
| corpus | span | [BD](corpus/span/BD/README.md) | — | 2433 | 1024 | 7.273 | 8.056 | 7.905 | 7.045 | 8.084 | 6.884 | 6.779 | 37.682 | 38.903 |  5 | 0.932× |
| corpus | span | [BP](corpus/span/BP/README.md) | — | 3439 | 1024 | 7.998 | 7.723 | 6.588 | 7.691 | 7.882 | 6.872 | 8.098 | 36.532 | 35.726 |  1 | 0.824× |
| corpus | span | [BW](corpus/span/BW/README.md) | — | 2654 | 1023 | 7.851 | 6.432 | 7.620 | 7.238 | 7.611 | 7.449 | 7.839 | 38.539 | 40.313 |  0 | 0.819× |
| stress | rect | [AN](reviews/rect/AN/REVIEW.md) | BW | 32768 | 1024 | 7.187 | 38.775 | 9.005 | 7.805 | 10.061 | 8.490 | 8.252 | 1796.563 | 46.935 |  2 | 1.086× |
| stress | rect | [BH](reviews/rect/BH/REVIEW.md) | CO | 32768 | 1024 | 6.092 | 6.670 | 7.159 | 6.299 | 5.752 | 5.971 | 7.697 | 59.811 | 37.379 |  3 | 0.944× |
| stress | rect | [BQ](reviews/rect/BQ/REVIEW.md) | R | 32768 | 1024 | 7.891 | 7.808 | 7.585 | 8.683 | 7.546 | 7.156 | 9.569 | 53.298 | 39.978 |  4 | 0.907× |
| stress | rect | [BY](reviews/rect/BY/REVIEW.md) | AM | 32768 | 1024 | 8.295 | 7.365 | 9.413 | 6.601 | 8.979 | 9.139 | 6.517 | 63.167 | 44.128 |  5 | 0.786× |
| stress | rect | [CR](reviews/rect/CR/REVIEW.md) | BD | 32768 | 768 | 6.448 | 6.196 | 6.611 | 6.686 | 7.083 | 6.110 | 6.890 | 45.023 | 39.652 |  4 | 0.948× |
| stress | rect | [V](reviews/rect/V/REVIEW.md) | BP | 32768 | 1024 | 12.446 | 39.956 | 10.795 | 7.501 | 12.573 | 11.109 | 12.627 | 1128.843 | 57.251 |  2 | 0.603× |
| stress | text | [AA](reviews/text/AA/REVIEW.md) | BY | 32768 | 1024 | 9.458 | 23.930 | 9.758 | 9.078 | 9.075 | 7.816 | 7.846 | 51.938 | 63.234 |  4 | 0.826× |
| stress | text | [AS](reviews/text/AS/REVIEW.md) | CR | 32768 | 1024 | 7.821 | 8.306 | 26.063 | 8.864 | 7.871 | 8.727 | 8.811 | 42.164 | 42.019 |  3 | 1.006× |
| stress | text | [BJ](reviews/text/BJ/REVIEW.md) | V | 25320 | 768 | 7.013 | 7.119 | 9.481 | 5.885 | 6.428 | 6.192 | 8.455 | 43.886 | 34.315 |  2 | 0.839× |
| stress | text | [BT](reviews/text/BT/REVIEW.md) | AN | 32768 | 115 | 7.328 | 7.198 | 11.272 | 7.851 | 15.219 | 7.406 | 7.258 | 37.153 | 37.457 |  0 | 0.982× |
| stress | text | [CI](reviews/text/CI/REVIEW.md) | BH | 32768 | 128 | 6.304 | 9.788 | 12.057 | 5.992 | 6.224 | 10.822 | 6.168 | 43.545 | 42.009 |  2 | 0.950× |
| stress | text | [D](reviews/text/D/REVIEW.md) | BQ | 80 | 1024 | 6.830 | 7.002 | 6.865 | 7.110 | 5.580 | 6.478 | 7.417 | 38.158 | 34.323 |  3 | 0.817× |
| stress | reach | [AE](reviews/reach/AE/REVIEW.md) | BT | 7168 | 1024 | 10.861 | 27.274 | 9.424 | 8.194 | 10.360 | 10.754 | 10.451 | 663.418 | 54.137 |  2 | 0.754× |
| stress | reach | [AY](reviews/reach/AY/REVIEW.md) | CI | 6144 | 1024 | 9.956 | 21.439 | 13.925 | 10.692 | 10.130 | 11.539 | 10.431 | 360.126 | 42.140 |  3 | 1.017× |
| stress | reach | [BO](reviews/reach/BO/REVIEW.md) | D | 7168 | 1024 | 6.955 | 31.245 | 12.131 | 9.589 | 10.966 | 6.359 | 6.427 | 909.882 | 51.989 |  4 | 0.914× |
| stress | reach | [BU](reviews/reach/BU/REVIEW.md) | AA | 7166 | 1024 | 9.211 | 7.509 | 8.411 | 8.140 | 8.574 | 8.637 | 9.153 | 44.064 | 51.477 |  0 | 0.815× |
| stress | reach | [CJ](reviews/reach/CJ/REVIEW.md) | AS | 4609 | 1024 | 11.493 | 15.692 | 9.871 | 7.186 | 8.065 | 26.652 | 12.061 | 263.479 | 41.958 |  2 | 0.625× |
| stress | reach | [G](reviews/reach/G/REVIEW.md) | BJ | 4917 | 821 | 8.027 | 7.059 | 7.070 | 6.318 | 6.820 | 7.127 | 7.729 | 39.803 | 46.711 |  2 | 0.787× |
| stress | span | [AM](reviews/span/AM/REVIEW.md) | BU | 32768 | 481 | 7.625 | 7.525 | 8.241 | 6.680 | 6.976 | 7.079 | 6.957 | 40.593 | 37.256 |  2 | 0.876× |
| stress | span | [BD](reviews/span/BD/REVIEW.md) | CJ | 32768 | 1024 | 7.794 | 7.439 | 7.717 | 8.013 | 7.623 | 7.558 | 7.468 | 49.792 | 43.008 |  0 | 0.954× |
| stress | span | [BP](reviews/span/BP/REVIEW.md) | G | 32768 | 512 | 7.916 | 7.667 | 7.850 | 7.378 | 7.501 | 8.144 | 7.914 | 42.989 | 39.628 |  2 | 0.932× |
| stress | span | [BW](reviews/span/BW/REVIEW.md) | AE | 32768 | 512 | 7.545 | 7.712 | 7.563 | 7.327 | 7.372 | 7.183 | 6.953 | 39.321 | 40.315 |  5 | 0.921× |
| stress | span | [CO](reviews/span/CO/REVIEW.md) | AY | 32768 | 1024 | 6.434 | 7.209 | 7.278 | 6.021 | 7.350 | 6.256 | 7.081 | 43.034 | 38.827 |  2 | 0.936× |
| stress | span | [R](reviews/span/R/REVIEW.md) | BO | 32768 | 1024 | 6.317 | 8.279 | 8.128 | 7.572 | 7.762 | 7.480 | 8.662 | 40.415 | 38.554 |  4 | 1.184× |

## Individual medians in pass 2

Times are milliseconds. The target column names the reviewed algorithm for a stress job. The ratio uses the fastest rival on that job. See the [method key](native/README.md).

| Set | Family | Job | Target | N | Q | A | 0 | 1 | 2 | 3 | 4 | 5 | P | F | Best | Ratio |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| corpus | rect | [CR](corpus/rect/CR/README.md) | — | 59323 | 1024 | 8.071 | 8.537 | 8.152 | 8.603 | 8.943 | 8.048 | 7.897 | 51.658 | 51.771 |  5 | 0.978× |
| corpus | rect | [V](corpus/rect/V/README.md) | — | 3439 | 1024 | 9.139 | 8.476 | 7.121 | 7.317 | 8.167 | 6.479 | 8.075 | 41.057 | 39.591 |  4 | 0.709× |
| corpus | rect | [AN](corpus/rect/AN/README.md) | — | 3439 | 1024 | 6.765 | 7.832 | 7.452 | 8.090 | 7.490 | 6.528 | 8.751 | 39.214 | 37.913 |  4 | 0.965× |
| corpus | rect | [BH](corpus/rect/BH/README.md) | — | 3439 | 1024 | 7.081 | 6.626 | 7.135 | 7.177 | 7.138 | 7.103 | 6.697 | 34.208 | 35.209 |  0 | 0.936× |
| corpus | rect | [BQ](corpus/rect/BQ/README.md) | — | 45724 | 1024 | 8.449 | 9.024 | 8.341 | 9.339 | 7.830 | 8.360 | 9.921 | 48.210 | 46.732 |  3 | 0.927× |
| corpus | rect | [BY](corpus/rect/BY/README.md) | — | 33349 | 1024 | 8.757 | 10.389 | 7.897 | 9.095 | 7.831 | 8.235 | 8.389 | 41.887 | 44.760 |  3 | 0.894× |
| corpus | text | [CI](corpus/text/CI/README.md) | — | 69571 | 365 | 6.945 | 7.829 | 6.390 | 7.245 | 8.041 | 8.121 | 6.753 | 33.866 | 34.992 |  1 | 0.920× |
| corpus | text | [D](corpus/text/D/README.md) | — | 43718 | 1024 | 8.406 | 7.453 | 8.581 | 7.660 | 8.260 | 9.540 | 7.908 | 35.688 | 35.215 |  0 | 0.887× |
| corpus | text | [AA](corpus/text/AA/README.md) | — | 127805 | 1024 | 9.360 | 8.655 | 8.928 | 8.241 | 9.475 | 9.021 | 7.733 | 37.839 | 37.228 |  5 | 0.826× |
| corpus | text | [AS](corpus/text/AS/README.md) | — | 130615 | 1024 | 8.231 | 8.102 | 7.819 | 7.888 | 8.761 | 8.645 | 7.960 | 36.818 | 38.863 |  1 | 0.950× |
| corpus | text | [BJ](corpus/text/BJ/README.md) | — | 131053 | 1024 | 9.600 | 15.366 | 10.128 | 9.214 | 12.768 | 11.291 | 10.054 | 44.884 | 46.985 |  2 | 0.960× |
| corpus | text | [BT](corpus/text/BT/README.md) | — | 126630 | 880 | 8.303 | 8.061 | 7.929 | 7.510 | 8.441 | 8.831 | 8.033 | 35.055 | 38.420 |  2 | 0.904× |
| corpus | reach | [CJ](corpus/reach/CJ/README.md) | — | 3439 | 1024 | 9.266 | 9.199 | 6.427 | 6.281 | 8.774 | 8.894 | 9.880 | 88.770 | 42.302 |  2 | 0.678× |
| corpus | reach | [G](corpus/reach/G/README.md) | — | 3439 | 1024 | 7.766 | 7.317 | 6.615 | 7.568 | 6.672 | 7.304 | 7.378 | 45.837 | 34.843 |  1 | 0.852× |
| corpus | reach | [AE](corpus/reach/AE/README.md) | — | 3439 | 1024 | 6.176 | 7.517 | 8.017 | 9.891 | 9.058 | 5.820 | 6.616 | 38.689 | 38.171 |  4 | 0.942× |
| corpus | reach | [AY](corpus/reach/AY/README.md) | — | 3439 | 1024 | 7.890 | 6.850 | 8.527 | 7.407 | 7.400 | 8.759 | 7.195 | 38.833 | 37.008 |  0 | 0.868× |
| corpus | reach | [BO](corpus/reach/BO/README.md) | — | 3439 | 1024 | 6.544 | 6.536 | 6.432 | 6.690 | 7.091 | 7.281 | 6.940 | 39.220 | 36.852 |  1 | 0.983× |
| corpus | reach | [BU](corpus/reach/BU/README.md) | — | 3439 | 1024 | 7.119 | 7.744 | 8.185 | 7.724 | 7.910 | 8.210 | 7.945 | 38.697 | 39.894 |  2 | 1.085× |
| corpus | span | [CO](corpus/span/CO/README.md) | — | 52482 | 1024 | 9.033 | 8.219 | 8.429 | 8.232 | 7.729 | 8.723 | 8.587 | 40.051 | 40.461 |  3 | 0.856× |
| corpus | span | [R](corpus/span/R/README.md) | — | 3439 | 1024 | 7.932 | 8.029 | 8.067 | 8.649 | 8.002 | 7.674 | 8.500 | 37.833 | 36.516 |  4 | 0.968× |
| corpus | span | [AM](corpus/span/AM/README.md) | — | 3439 | 1024 | 8.017 | 8.027 | 8.277 | 8.133 | 7.856 | 8.678 | 7.457 | 37.388 | 37.768 |  5 | 0.930× |
| corpus | span | [BD](corpus/span/BD/README.md) | — | 2433 | 1024 | 6.758 | 7.050 | 6.505 | 7.451 | 6.917 | 6.247 | 7.241 | 31.948 | 36.927 |  4 | 0.924× |
| corpus | span | [BP](corpus/span/BP/README.md) | — | 3439 | 1024 | 7.301 | 6.708 | 6.942 | 7.073 | 6.962 | 7.563 | 7.255 | 34.633 | 36.054 |  0 | 0.919× |
| corpus | span | [BW](corpus/span/BW/README.md) | — | 2654 | 1023 | 6.943 | 7.458 | 7.356 | 7.705 | 7.441 | 7.097 | 6.571 | 35.453 | 35.210 |  5 | 0.946× |
| stress | rect | [AN](reviews/rect/AN/REVIEW.md) | BW | 32768 | 1024 | 12.693 | 39.931 | 10.404 | 10.125 | 11.737 | 11.704 | 10.707 | 1168.062 | 46.108 |  2 | 0.798× |
| stress | rect | [BH](reviews/rect/BH/REVIEW.md) | CO | 32768 | 1024 | 8.549 | 7.623 | 9.910 | 7.844 | 7.805 | 9.777 | 7.383 | 51.346 | 38.263 |  5 | 0.864× |
| stress | rect | [BQ](reviews/rect/BQ/REVIEW.md) | R | 32768 | 1024 | 7.981 | 7.472 | 9.082 | 8.013 | 7.871 | 8.605 | 8.826 | 48.257 | 39.208 |  0 | 0.936× |
| stress | rect | [BY](reviews/rect/BY/REVIEW.md) | AM | 32768 | 1024 | 7.598 | 8.780 | 8.845 | 8.109 | 8.330 | 8.868 | 7.672 | 48.397 | 38.195 |  5 | 1.010× |
| stress | rect | [CR](reviews/rect/CR/REVIEW.md) | BD | 32768 | 768 | 7.306 | 7.779 | 7.180 | 7.908 | 7.553 | 7.721 | 7.795 | 39.058 | 38.203 |  1 | 0.983× |
| stress | rect | [V](reviews/rect/V/REVIEW.md) | BP | 32768 | 1024 | 11.012 | 43.370 | 12.596 | 11.131 | 10.304 | 11.960 | 8.760 | 837.090 | 59.899 |  5 | 0.795× |
| stress | text | [AA](reviews/text/AA/REVIEW.md) | BY | 32768 | 1024 | 7.003 | 23.776 | 7.357 | 6.499 | 8.754 | 7.063 | 6.463 | 42.739 | 53.445 |  5 | 0.923× |
| stress | text | [AS](reviews/text/AS/REVIEW.md) | CR | 32768 | 1024 | 9.156 | 7.550 | 23.918 | 6.993 | 9.125 | 7.615 | 9.010 | 37.357 | 35.575 |  2 | 0.764× |
| stress | text | [BJ](reviews/text/BJ/REVIEW.md) | V | 25320 | 768 | 7.409 | 9.238 | 8.532 | 7.339 | 8.070 | 7.817 | 7.957 | 36.985 | 31.154 |  2 | 0.991× |
| stress | text | [BT](reviews/text/BT/REVIEW.md) | AN | 32768 | 115 | 7.303 | 7.216 | 12.203 | 7.273 | 14.289 | 8.375 | 8.060 | 32.985 | 35.013 |  0 | 0.988× |
| stress | text | [CI](reviews/text/CI/REVIEW.md) | BH | 32768 | 128 | 7.887 | 11.230 | 11.923 | 7.754 | 8.616 | 12.183 | 8.255 | 42.134 | 38.063 |  2 | 0.983× |
| stress | text | [D](reviews/text/D/REVIEW.md) | BQ | 80 | 1024 | 8.556 | 8.776 | 7.992 | 8.396 | 7.758 | 8.563 | 8.438 | 36.076 | 35.690 |  3 | 0.907× |
| stress | reach | [AE](reviews/reach/AE/REVIEW.md) | BT | 7168 | 1024 | 6.892 | 25.085 | 10.852 | 8.860 | 6.755 | 7.579 | 7.952 | 554.806 | 47.275 |  3 | 0.980× |
| stress | reach | [AY](reviews/reach/AY/REVIEW.md) | CI | 6144 | 1024 | 7.675 | 21.749 | 16.388 | 8.788 | 10.666 | 8.208 | 10.786 | 292.099 | 46.317 |  4 | 1.069× |
| stress | reach | [BO](reviews/reach/BO/REVIEW.md) | D | 7168 | 1024 | 10.183 | 35.560 | 11.868 | 12.659 | 9.707 | 7.746 | 11.137 | 793.642 | 56.807 |  4 | 0.761× |
| stress | reach | [BU](reviews/reach/BU/REVIEW.md) | AA | 7166 | 1024 | 9.548 | 9.915 | 9.987 | 10.054 | 8.490 | 7.882 | 9.210 | 39.170 | 46.068 |  4 | 0.826× |
| stress | reach | [CJ](reviews/reach/CJ/REVIEW.md) | AS | 4609 | 1024 | 8.710 | 15.941 | 9.293 | 8.075 | 10.399 | 26.497 | 10.738 | 208.730 | 44.279 |  2 | 0.927× |
| stress | reach | [G](reviews/reach/G/REVIEW.md) | BJ | 4917 | 821 | 7.676 | 7.916 | 7.522 | 8.639 | 7.894 | 7.769 | 8.412 | 41.315 | 45.109 |  1 | 0.980× |
| stress | span | [AM](reviews/span/AM/REVIEW.md) | BU | 32768 | 481 | 7.430 | 7.618 | 8.138 | 7.732 | 7.845 | 9.205 | 7.970 | 39.285 | 37.626 |  0 | 1.025× |
| stress | span | [BD](reviews/span/BD/REVIEW.md) | CJ | 32768 | 1024 | 8.066 | 8.225 | 8.829 | 8.457 | 8.325 | 8.587 | 8.535 | 49.822 | 37.707 |  0 | 1.020× |
| stress | span | [BP](reviews/span/BP/REVIEW.md) | G | 32768 | 512 | 7.973 | 8.787 | 8.061 | 7.779 | 9.165 | 8.558 | 7.701 | 38.859 | 38.810 |  5 | 0.966× |
| stress | span | [BW](reviews/span/BW/REVIEW.md) | AE | 32768 | 512 | 8.102 | 7.435 | 8.000 | 7.039 | 8.046 | 7.832 | 7.441 | 36.810 | 35.483 |  2 | 0.869× |
| stress | span | [CO](reviews/span/CO/REVIEW.md) | AY | 32768 | 1024 | 7.996 | 7.477 | 7.670 | 8.566 | 8.187 | 7.764 | 7.495 | 42.156 | 35.951 |  0 | 0.935× |
| stress | span | [R](reviews/span/R/REVIEW.md) | BO | 32768 | 1024 | 8.163 | 7.327 | 7.381 | 8.272 | 7.611 | 6.978 | 6.498 | 41.111 | 36.879 |  5 | 0.796× |
