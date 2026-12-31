# A checked query from Python startup to exit

[Plan](README.md) · [Pass one](measurements/source-1.jsonl) · [Pass two](measurements/source-2.jsonl) · [Audit](audit.py)

Across the 72 reserved application jobs, the direct comprehensions took 1.366× and 1.323× the time of the checked query. The checked query won 17 and 26 of those comparisons. It missed the full twofold target. The target applies to each size in both passes and allows no individual reserved job to take more than 10% longer than its direct counterpart.

The [released package](https://github.com/hugolikesC/speedups/releases/tag/v0.24.0) ran on one Apple Silicon Mac using the portable wheel on CPython 3.13.18 and 3.15.3. All 5,160 commands returned the expected output bytes and exited without errors. The second pass reversed the full sequence of jobs and each job’s command order. This changes order and Python version together. It is not a separate hardware replication.

The timer includes launching a fresh Python process, imports, reading the JSON input, creating tuples, any parsing and checks inside the method, the calculation, writing an integer and process exit. Input generation, installation and checking the reply are outside the clock. The interpreter starts fresh but the OS can retain file pages and the installed package can have bytecode. Each timing is a single calculation. Medians use five separate processes.

## Comparisons

* A uses the public query interface with its normal row checks.
* D executes the original generator expression with the built-in sum.
* U uses the same interface as A with prevalidated rows, skipping the field checks.
* X is a manual solution for the familiar application’s structure and formula.

Each ratio divides the rival’s sum of job medians by A’s sum. Values above one favor A. The win, tie and loss counts refer to A. Totals give more weight to long jobs. Read the wins and the worst cases as well as the aggregate.

| Pass | Set | Size | Rival | Jobs | Ratio | A wins | Ties | Losses | Min | Max |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Reserved | all | D | 72 | 1.366× | 17 | 0 | 55 | 0.747× | 6.794× |
| 1 | Reserved | all | U | 72 | 0.998× | 33 | 0 | 39 | 0.820× | 1.175× |
| 1 | Reserved | small | D | 24 | 0.903× | 1 | 0 | 23 | 0.747× | 1.019× |
| 1 | Reserved | small | U | 24 | 0.998× | 14 | 0 | 10 | 0.820× | 1.175× |
| 1 | Reserved | middle | D | 24 | 0.936× | 1 | 0 | 23 | 0.861× | 1.015× |
| 1 | Reserved | middle | U | 24 | 1.000× | 10 | 0 | 14 | 0.887× | 1.108× |
| 1 | Reserved | large | D | 24 | 2.193× | 15 | 0 | 9 | 0.875× | 6.794× |
| 1 | Reserved | large | U | 24 | 0.996× | 9 | 0 | 15 | 0.846× | 1.160× |
| 1 | Familiar | all | D | 72 | 1.499× | 20 | 0 | 52 | 0.803× | 14.979× |
| 1 | Familiar | all | U | 72 | 0.993× | 36 | 0 | 36 | 0.814× | 1.216× |
| 1 | Familiar | all | X | 72 | 0.930× | 8 | 0 | 64 | 0.804× | 1.190× |
| 1 | Familiar | small | D | 24 | 0.898× | 1 | 0 | 23 | 0.803× | 1.047× |
| 1 | Familiar | small | U | 24 | 0.990× | 11 | 0 | 13 | 0.884× | 1.098× |
| 1 | Familiar | small | X | 24 | 0.933× | 3 | 0 | 21 | 0.804× | 1.190× |
| 1 | Familiar | middle | D | 24 | 0.946× | 4 | 0 | 20 | 0.840× | 1.200× |
| 1 | Familiar | middle | U | 24 | 0.997× | 12 | 0 | 12 | 0.867× | 1.100× |
| 1 | Familiar | middle | X | 24 | 0.928× | 2 | 0 | 22 | 0.823× | 1.068× |
| 1 | Familiar | large | D | 24 | 2.598× | 15 | 0 | 9 | 0.886× | 14.979× |
| 1 | Familiar | large | U | 24 | 0.992× | 13 | 0 | 11 | 0.814× | 1.216× |
| 1 | Familiar | large | X | 24 | 0.929× | 3 | 0 | 21 | 0.806× | 1.159× |
| 2 | Reserved | all | D | 72 | 1.323× | 26 | 0 | 46 | 0.793× | 5.899× |
| 2 | Reserved | all | U | 72 | 0.994× | 38 | 0 | 34 | 0.758× | 1.182× |
| 2 | Reserved | small | D | 24 | 0.943× | 3 | 0 | 21 | 0.793× | 1.043× |
| 2 | Reserved | small | U | 24 | 1.015× | 16 | 0 | 8 | 0.889× | 1.107× |
| 2 | Reserved | middle | D | 24 | 0.950× | 6 | 0 | 18 | 0.835× | 1.124× |
| 2 | Reserved | middle | U | 24 | 0.999× | 10 | 0 | 14 | 0.886× | 1.143× |
| 2 | Reserved | large | D | 24 | 2.011× | 17 | 0 | 7 | 0.831× | 5.899× |
| 2 | Reserved | large | U | 24 | 0.969× | 12 | 0 | 12 | 0.758× | 1.182× |
| 2 | Familiar | all | D | 72 | 1.381× | 22 | 0 | 50 | 0.727× | 10.470× |
| 2 | Familiar | all | U | 72 | 0.998× | 33 | 0 | 39 | 0.761× | 1.303× |
| 2 | Familiar | all | X | 72 | 0.938× | 11 | 0 | 61 | 0.772× | 1.255× |
| 2 | Familiar | small | D | 24 | 0.922× | 2 | 0 | 22 | 0.727× | 1.103× |
| 2 | Familiar | small | U | 24 | 0.995× | 12 | 0 | 12 | 0.852× | 1.111× |
| 2 | Familiar | small | X | 24 | 0.910× | 1 | 0 | 23 | 0.794× | 1.011× |
| 2 | Familiar | middle | D | 24 | 0.934× | 4 | 0 | 20 | 0.820× | 1.086× |
| 2 | Familiar | middle | U | 24 | 0.985× | 10 | 0 | 14 | 0.761× | 1.142× |
| 2 | Familiar | middle | X | 24 | 0.939× | 3 | 0 | 21 | 0.772× | 1.116× |
| 2 | Familiar | large | D | 24 | 2.267× | 16 | 0 | 8 | 0.857× | 10.470× |
| 2 | Familiar | large | U | 24 | 1.015× | 11 | 0 | 13 | 0.843× | 1.303× |
| 2 | Familiar | large | X | 24 | 0.966× | 7 | 0 | 17 | 0.816× | 1.255× |

## Where time went

The following sums and ratios include only the 24 large reserved jobs. A small number of direct loops can outweigh many short ones.

* Pass 1 had D total 2.694 s and A total 1.228 s. The largest ratio was [R](new/R/README.md) at 6.794× and the smallest was [BO](new/BO/README.md) at 0.875×. Excluding the longest D job, the ratio of sums was 1.934×.
* Pass 2 had D total 2.376 s and A total 1.181 s. The largest ratio was [BP](new/BP/README.md) at 5.899× and the smallest was [CJ](new/CJ/README.md) at 0.831×. Excluding the longest D job, the ratio of sums was 1.798×.

## Four independent lists

The [controlled calculation](control.py) has a separate algebraic check. All four lists have the same length. This example holds the formula constant and changes only the list size and seed. It is deliberately excluded from every application total.

| Pass | Rows per list | Choices | A ms | D ms | U ms | D/A |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 | 1 | 48.503 | 42.146 | 45.219 | 0.869× |
| 1 | 16 | 65,536 | 46.755 | 47.924 | 45.969 | 1.025× |
| 1 | 64 | 16,777,216 | 61.125 | 880.596 | 55.674 | 14.407× |
| 1 | 96 | 84,934,656 | 53.263 | 4140.670 | 61.909 | 77.740× |
| 2 | 1 | 1 | 39.511 | 37.303 | 43.566 | 0.944× |
| 2 | 16 | 65,536 | 46.495 | 44.611 | 49.118 | 0.959× |
| 2 | 64 | 16,777,216 | 57.899 | 789.769 | 49.993 | 13.640× |
| 2 | 96 | 84,934,656 | 53.847 | 3802.717 | 43.731 | 70.620× |

## Installed Python sources

The two environments reported the same source file fingerprints. The launcher obtains these from the installed package and records the runtime version outside the measurement loop. The offline checker verifies agreement, not the identity or state of an external machine.

* `__init__.py` has SHA-256 `484f66adafb7e35dec2cb479e04f5c93219398f1d4655672eed9063626bdf858`.
* `_groups.py` has SHA-256 `8cf76320e5da27610736baf7e3c9d168d1f565b563f1d05bb1d7f3663bf77bb1`.
* `_moments.py` has SHA-256 `278f307433a40fe7f516bcab76d41baead822e79988dd895bf7d0cdcdc8aecab`.
* `accelerator.py` has SHA-256 `696f99238e38cb6c5fcff0bb18a97c1b341a57e85526a515abcca36f30cc65e3`.
* `sum_query.py` has SHA-256 `1aa07147e2254a2d60e83f0853677aa314ed503aeef4c9ba7c005e0c1d623d94`.

## Pass 1 medians in milliseconds

The choices column counts all possible tuples before filtering. A row filter inside an early loop can avoid many inner iterations even in D. The job links give the formula’s meaning. The X links describe the manual algorithm.

| Set | Job | Size | Table lengths | Filters | Choices | A | D | U | X | D/A |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Reserved | [D](new/D/README.md) | small | 4 × 1 × 2 × 1 | 0 | 8 | 48.473 | 46.350 | 50.957 | — | 0.956× |
| Reserved | [G](new/G/README.md) | small | 4 × 1 × 2 × 2 | 3 | 16 | 46.199 | 41.571 | 45.564 | — | 0.900× |
| Reserved | [R](new/R/README.md) | small | 4 × 2 × 2 | 2 | 16 | 45.664 | 42.795 | 47.337 | — | 0.937× |
| Reserved | [V](new/V/README.md) | small | 4 × 3 × 2 × 3 | 3 | 72 | 51.368 | 41.828 | 46.564 | — | 0.814× |
| Reserved | [AA](new/AA/README.md) | small | 4 × 2 × 1 × 1 | 0 | 8 | 43.941 | 44.774 | 44.385 | — | 1.019× |
| Reserved | [AE](new/AE/README.md) | small | 4 × 3 × 1 × 2 | 3 | 24 | 45.681 | 44.445 | 46.982 | — | 0.973× |
| Reserved | [AM](new/AM/README.md) | small | 1 × 4 × 3 | 2 | 12 | 45.995 | 42.178 | 45.012 | — | 0.917× |
| Reserved | [AN](new/AN/README.md) | small | 4 × 4 × 1 × 4 | 3 | 64 | 46.625 | 44.104 | 47.551 | — | 0.946× |
| Reserved | [AS](new/AS/README.md) | small | 4 × 1 × 1 × 2 | 0 | 8 | 46.233 | 40.988 | 46.211 | — | 0.887× |
| Reserved | [AY](new/AY/README.md) | small | 4 × 1 × 1 × 1 | 3 | 4 | 51.006 | 47.998 | 45.055 | — | 0.941× |
| Reserved | [BD](new/BD/README.md) | small | 4 × 1 × 1 | 2 | 4 | 49.549 | 41.172 | 52.167 | — | 0.831× |
| Reserved | [BH](new/BH/README.md) | small | 4 × 3 × 4 × 4 | 3 | 192 | 43.974 | 41.250 | 46.672 | — | 0.938× |
| Reserved | [BJ](new/BJ/README.md) | small | 4 × 4 × 4 × 4 | 0 | 256 | 48.326 | 47.416 | 48.748 | — | 0.981× |
| Reserved | [BO](new/BO/README.md) | small | 2 × 4 × 2 × 1 | 3 | 16 | 51.565 | 47.732 | 53.257 | — | 0.926× |
| Reserved | [BP](new/BP/README.md) | small | 4 × 2 × 2 | 2 | 16 | 48.066 | 41.711 | 45.837 | — | 0.868× |
| Reserved | [BQ](new/BQ/README.md) | small | 4 × 2 × 4 × 4 | 3 | 128 | 45.791 | 39.339 | 45.941 | — | 0.859× |
| Reserved | [BT](new/BT/README.md) | small | 4 × 1 × 1 × 2 | 0 | 8 | 48.046 | 43.643 | 43.259 | — | 0.908× |
| Reserved | [BU](new/BU/README.md) | small | 4 × 1 × 2 × 2 | 3 | 16 | 48.347 | 41.121 | 48.184 | — | 0.851× |
| Reserved | [BW](new/BW/README.md) | small | 4 × 2 × 2 | 2 | 16 | 44.893 | 42.145 | 47.387 | — | 0.939× |
| Reserved | [BY](new/BY/README.md) | small | 4 × 2 × 3 × 4 | 3 | 96 | 44.115 | 39.984 | 44.980 | — | 0.906× |
| Reserved | [CI](new/CI/README.md) | small | 4 × 1 × 1 × 1 | 0 | 4 | 44.954 | 39.752 | 44.142 | — | 0.884× |
| Reserved | [CJ](new/CJ/README.md) | small | 4 × 3 × 2 × 4 | 3 | 96 | 46.202 | 41.823 | 47.817 | — | 0.905× |
| Reserved | [CO](new/CO/README.md) | small | 4 × 4 × 4 | 2 | 64 | 53.962 | 40.327 | 44.268 | — | 0.747× |
| Reserved | [CR](new/CR/README.md) | small | 2 × 4 × 4 × 4 | 3 | 128 | 46.284 | 40.333 | 54.407 | — | 0.871× |
| Reserved | [D](new/D/README.md) | middle | 24 × 3 × 12 × 6 | 0 | 5,184 | 48.532 | 41.796 | 47.992 | — | 0.861× |
| Reserved | [G](new/G/README.md) | middle | 24 × 6 × 8 × 12 | 3 | 13,824 | 48.907 | 46.129 | 49.231 | — | 0.943× |
| Reserved | [R](new/R/README.md) | middle | 72 × 24 × 36 | 2 | 62,208 | 46.623 | 46.518 | 46.214 | — | 0.998× |
| Reserved | [V](new/V/README.md) | middle | 24 × 18 × 12 × 16 | 3 | 82,944 | 46.449 | 41.885 | 46.038 | — | 0.902× |
| Reserved | [AA](new/AA/README.md) | middle | 24 × 12 × 6 × 3 | 0 | 5,184 | 50.543 | 48.637 | 48.111 | — | 0.962× |
| Reserved | [AE](new/AE/README.md) | middle | 24 × 13 × 2 × 5 | 3 | 3,120 | 52.258 | 46.709 | 49.975 | — | 0.894× |
| Reserved | [AM](new/AM/README.md) | middle | 12 × 72 × 54 | 2 | 46,656 | 53.486 | 47.312 | 47.783 | — | 0.885× |
| Reserved | [AN](new/AN/README.md) | middle | 24 × 8 × 6 × 6 | 3 | 6,912 | 48.157 | 45.025 | 51.018 | — | 0.935× |
| Reserved | [AS](new/AS/README.md) | middle | 24 × 6 × 3 × 12 | 0 | 5,184 | 43.623 | 42.946 | 48.080 | — | 0.984× |
| Reserved | [AY](new/AY/README.md) | middle | 24 × 12 × 6 × 3 | 3 | 5,184 | 48.991 | 45.193 | 49.215 | — | 0.922× |
| Reserved | [BD](new/BD/README.md) | middle | 72 × 9 × 12 | 2 | 7,776 | 43.609 | 42.703 | 47.375 | — | 0.979× |
| Reserved | [BH](new/BH/README.md) | middle | 24 × 13 × 11 × 10 | 3 | 34,320 | 50.404 | 44.357 | 47.394 | — | 0.880× |
| Reserved | [BJ](new/BJ/README.md) | middle | 24 × 12 × 6 × 4 | 0 | 6,912 | 48.326 | 43.915 | 42.875 | — | 0.909× |
| Reserved | [BO](new/BO/README.md) | middle | 12 × 24 × 8 × 6 | 3 | 13,824 | 47.857 | 41.601 | 49.520 | — | 0.869× |
| Reserved | [BP](new/BP/README.md) | middle | 72 × 36 × 24 | 2 | 62,208 | 49.487 | 48.672 | 49.301 | — | 0.984× |
| Reserved | [BQ](new/BQ/README.md) | middle | 24 × 12 × 12 × 18 | 3 | 62,208 | 43.952 | 40.925 | 41.890 | — | 0.931× |
| Reserved | [BT](new/BT/README.md) | middle | 24 × 3 × 2 × 5 | 0 | 720 | 45.943 | 44.792 | 45.652 | — | 0.975× |
| Reserved | [BU](new/BU/README.md) | middle | 24 × 6 × 4 × 6 | 3 | 3,456 | 46.270 | 42.706 | 48.773 | — | 0.923× |
| Reserved | [BW](new/BW/README.md) | middle | 72 × 36 × 24 | 2 | 62,208 | 45.448 | 45.223 | 43.973 | — | 0.995× |
| Reserved | [BY](new/BY/README.md) | middle | 24 × 12 × 9 × 12 | 3 | 31,104 | 46.749 | 42.860 | 46.216 | — | 0.917× |
| Reserved | [CI](new/CI/README.md) | middle | 24 × 6 × 4 × 3 | 0 | 1,728 | 47.980 | 44.495 | 50.051 | — | 0.927× |
| Reserved | [CJ](new/CJ/README.md) | middle | 24 × 15 × 12 × 6 | 3 | 25,920 | 46.678 | 43.922 | 44.976 | — | 0.941× |
| Reserved | [CO](new/CO/README.md) | middle | 72 × 18 × 72 | 2 | 93,312 | 44.040 | 44.708 | 48.806 | — | 1.015× |
| Reserved | [CR](new/CR/README.md) | middle | 8 × 8 × 24 × 24 | 3 | 36,864 | 43.561 | 41.849 | 46.965 | — | 0.961× |
| Reserved | [D](new/D/README.md) | large | 72 × 9 × 36 × 18 | 0 | 419,904 | 51.496 | 120.003 | 59.739 | — | 2.330× |
| Reserved | [G](new/G/README.md) | large | 72 × 18 × 24 × 36 | 3 | 1,119,744 | 49.153 | 45.990 | 47.821 | — | 0.936× |
| Reserved | [R](new/R/README.md) | large | 300 × 100 × 150 | 2 | 4,500,000 | 65.527 | 445.182 | 59.241 | — | 6.794× |
| Reserved | [V](new/V/README.md) | large | 72 × 54 × 36 × 48 | 3 | 6,718,464 | 56.179 | 138.565 | 53.844 | — | 2.466× |
| Reserved | [AA](new/AA/README.md) | large | 72 × 36 × 18 × 9 | 0 | 419,904 | 51.257 | 140.289 | 59.264 | — | 2.737× |
| Reserved | [AE](new/AE/README.md) | large | 72 × 59 × 7 × 15 | 3 | 446,040 | 49.522 | 44.175 | 43.719 | — | 0.892× |
| Reserved | [AM](new/AM/README.md) | large | 50 × 300 × 225 | 2 | 3,375,000 | 55.383 | 264.803 | 53.495 | — | 4.781× |
| Reserved | [AN](new/AN/README.md) | large | 72 × 8 × 18 × 6 | 3 | 62,208 | 46.059 | 41.156 | 48.691 | — | 0.894× |
| Reserved | [AS](new/AS/README.md) | large | 72 × 18 × 9 × 36 | 0 | 419,904 | 52.573 | 92.910 | 50.989 | — | 1.767× |
| Reserved | [AY](new/AY/README.md) | large | 72 × 33 × 18 × 9 | 3 | 384,912 | 47.838 | 44.078 | 45.428 | — | 0.921× |
| Reserved | [BD](new/BD/README.md) | large | 300 × 38 × 50 | 2 | 570,000 | 50.398 | 69.546 | 48.772 | — | 1.380× |
| Reserved | [BH](new/BH/README.md) | large | 72 × 41 × 11 × 10 | 3 | 324,720 | 47.598 | 44.156 | 46.534 | — | 0.928× |
| Reserved | [BJ](new/BJ/README.md) | large | 72 × 12 × 6 × 4 | 0 | 20,736 | 43.910 | 47.609 | 49.228 | — | 1.084× |
| Reserved | [BO](new/BO/README.md) | large | 36 × 72 × 24 × 18 | 3 | 1,119,744 | 56.062 | 49.070 | 53.482 | — | 0.875× |
| Reserved | [BP](new/BP/README.md) | large | 300 × 150 × 100 | 2 | 4,500,000 | 59.021 | 398.933 | 63.188 | — | 6.759× |
| Reserved | [BQ](new/BQ/README.md) | large | 72 × 36 × 12 × 18 | 3 | 559,872 | 46.865 | 62.255 | 46.096 | — | 1.328× |
| Reserved | [BT](new/BT/README.md) | large | 72 × 5 × 3 × 9 | 0 | 9,720 | 42.430 | 46.908 | 43.622 | — | 1.106× |
| Reserved | [BU](new/BU/README.md) | large | 72 × 18 × 10 × 18 | 3 | 233,280 | 49.445 | 43.912 | 48.573 | — | 0.888× |
| Reserved | [BW](new/BW/README.md) | large | 300 × 150 × 100 | 2 | 4,500,000 | 65.035 | 269.051 | 55.023 | — | 4.137× |
| Reserved | [BY](new/BY/README.md) | large | 72 × 36 × 18 × 36 | 3 | 1,679,616 | 48.009 | 52.501 | 45.494 | — | 1.094× |
| Reserved | [CI](new/CI/README.md) | large | 72 × 18 × 12 × 9 | 0 | 139,968 | 46.668 | 61.660 | 47.875 | — | 1.321× |
| Reserved | [CJ](new/CJ/README.md) | large | 72 × 45 × 36 × 6 | 3 | 699,840 | 43.816 | 43.122 | 49.668 | — | 0.984× |
| Reserved | [CO](new/CO/README.md) | large | 300 × 18 × 300 | 2 | 1,620,000 | 54.177 | 81.996 | 56.996 | — | 1.513× |
| Reserved | [CR](new/CR/README.md) | large | 24 × 24 × 72 × 52 | 3 | 2,156,544 | 49.984 | 46.098 | 46.812 | — | 0.922× |
| Familiar | [D](applications/D/README.md) | small | 4 × 1 × 1 | 0 | 4 | 47.890 | 44.655 | 48.439 | [41.202](specialists/D/README.md) | 0.932× |
| Familiar | [G](applications/G/README.md) | small | 4 × 2 × 1 × 1 | 0 | 8 | 46.546 | 45.025 | 47.546 | [43.993](specialists/G/README.md) | 0.967× |
| Familiar | [R](applications/R/README.md) | small | 4 × 2 × 1 | 0 | 8 | 49.296 | 41.619 | 47.805 | [43.471](specialists/R/README.md) | 0.844× |
| Familiar | [V](applications/V/README.md) | small | 4 × 2 × 2 × 1 | 0 | 16 | 45.041 | 41.980 | 43.947 | [45.414](specialists/V/README.md) | 0.932× |
| Familiar | [AA](applications/AA/README.md) | small | 4 × 1 × 1 | 0 | 4 | 52.747 | 43.730 | 48.393 | [45.673](specialists/AA/README.md) | 0.829× |
| Familiar | [AE](applications/AE/README.md) | small | 4 × 1 × 1 × 1 | 0 | 4 | 45.840 | 42.123 | 48.692 | [44.961](specialists/AE/README.md) | 0.919× |
| Familiar | [AM](applications/AM/README.md) | small | 4 × 3 × 2 | 2 | 24 | 51.440 | 43.843 | 50.497 | [47.707](specialists/AM/README.md) | 0.852× |
| Familiar | [AN](applications/AN/README.md) | small | 4 × 4 × 4 × 3 | 3 | 192 | 49.811 | 41.603 | 47.565 | [45.358](specialists/AN/README.md) | 0.835× |
| Familiar | [AS](applications/AS/README.md) | small | 4 × 4 × 4 | 2 | 64 | 47.676 | 41.232 | 49.887 | [45.158](specialists/AS/README.md) | 0.865× |
| Familiar | [AY](applications/AY/README.md) | small | 2 × 4 × 1 × 4 | 3 | 32 | 44.752 | 42.199 | 45.170 | [41.833](specialists/AY/README.md) | 0.943× |
| Familiar | [BD](applications/BD/README.md) | small | 4 × 2 × 1 | 2 | 8 | 42.940 | 40.690 | 43.848 | [40.822](specialists/BD/README.md) | 0.948× |
| Familiar | [BH](applications/BH/README.md) | small | 4 × 1 × 4 × 3 | 3 | 48 | 50.094 | 44.094 | 47.238 | [44.657](specialists/BH/README.md) | 0.880× |
| Familiar | [BJ](applications/BJ/README.md) | small | 4 × 3 × 4 | 2 | 48 | 47.883 | 39.947 | 42.346 | [40.869](specialists/BJ/README.md) | 0.834× |
| Familiar | [BO](applications/BO/README.md) | small | 4 × 2 × 2 × 1 | 3 | 16 | 46.251 | 44.135 | 43.436 | [44.706](specialists/BO/README.md) | 0.954× |
| Familiar | [BP](applications/BP/README.md) | small | 4 × 2 × 2 | 2 | 16 | 49.059 | 39.398 | 44.669 | [39.440](specialists/BP/README.md) | 0.803× |
| Familiar | [BQ](applications/BQ/README.md) | small | 4 × 2 × 1 × 2 | 3 | 16 | 41.367 | 36.841 | 41.360 | [37.775](specialists/BQ/README.md) | 0.891× |
| Familiar | [BT](applications/BT/README.md) | small | 4 × 4 × 2 | 2 | 32 | 45.696 | 40.527 | 50.165 | [54.379](specialists/BT/README.md) | 0.887× |
| Familiar | [BU](applications/BU/README.md) | small | 4 × 1 × 4 × 2 | 3 | 32 | 45.429 | 43.861 | 47.645 | [41.831](specialists/BU/README.md) | 0.965× |
| Familiar | [BW](applications/BW/README.md) | small | 4 × 2 × 2 | 2 | 16 | 47.907 | 42.388 | 49.314 | [48.854](specialists/BW/README.md) | 0.885× |
| Familiar | [BY](applications/BY/README.md) | small | 4 × 2 × 1 × 2 | 3 | 16 | 44.538 | 40.137 | 46.609 | [41.361](specialists/BY/README.md) | 0.901× |
| Familiar | [CI](applications/CI/README.md) | small | 4 × 1 × 4 | 2 | 16 | 48.415 | 40.920 | 46.317 | [44.964](specialists/CI/README.md) | 0.845× |
| Familiar | [CJ](applications/CJ/README.md) | small | 2 × 4 × 2 × 2 | 3 | 32 | 46.336 | 43.237 | 46.913 | [42.631](specialists/CJ/README.md) | 0.933× |
| Familiar | [CO](applications/CO/README.md) | small | 4 × 4 × 4 | 2 | 64 | 48.252 | 43.356 | 46.568 | [43.754](specialists/CO/README.md) | 0.899× |
| Familiar | [CR](applications/CR/README.md) | small | 2 × 4 × 3 × 3 | 3 | 72 | 44.442 | 46.532 | 44.246 | [42.866](specialists/CR/README.md) | 1.047× |
| Familiar | [D](applications/D/README.md) | middle | 72 × 9 × 18 | 0 | 11,664 | 45.412 | 44.465 | 49.971 | [43.914](specialists/D/README.md) | 0.979× |
| Familiar | [G](applications/G/README.md) | middle | 24 × 4 × 2 × 2 | 0 | 384 | 47.198 | 47.583 | 51.755 | [49.636](specialists/G/README.md) | 1.008× |
| Familiar | [R](applications/R/README.md) | middle | 72 × 36 × 18 | 0 | 46,656 | 45.757 | 54.897 | 45.628 | [43.610](specialists/R/README.md) | 1.200× |
| Familiar | [V](applications/V/README.md) | middle | 24 × 12 × 8 × 6 | 0 | 13,824 | 50.632 | 52.562 | 51.240 | [49.778](specialists/V/README.md) | 1.038× |
| Familiar | [AA](applications/AA/README.md) | middle | 72 × 18 × 9 | 0 | 11,664 | 48.007 | 43.131 | 41.635 | [40.505](specialists/AA/README.md) | 0.898× |
| Familiar | [AE](applications/AE/README.md) | middle | 24 × 6 × 3 × 3 | 0 | 1,296 | 54.260 | 46.147 | 51.268 | [49.041](specialists/AE/README.md) | 0.850× |
| Familiar | [AM](applications/AM/README.md) | middle | 72 × 21 × 22 | 2 | 33,264 | 50.581 | 47.316 | 48.997 | [46.315](specialists/AM/README.md) | 0.935× |
| Familiar | [AN](applications/AN/README.md) | middle | 24 × 8 × 5 × 16 | 3 | 15,360 | 44.906 | 41.761 | 46.079 | [41.990](specialists/AN/README.md) | 0.930× |
| Familiar | [AS](applications/AS/README.md) | middle | 72 × 42 × 14 | 2 | 42,336 | 48.340 | 43.776 | 49.451 | [43.935](specialists/AS/README.md) | 0.906× |
| Familiar | [AY](applications/AY/README.md) | middle | 8 × 24 × 4 × 4 | 3 | 3,072 | 43.952 | 41.620 | 46.405 | [41.008](specialists/AY/README.md) | 0.947× |
| Familiar | [BD](applications/BD/README.md) | middle | 72 × 18 × 12 | 2 | 15,552 | 49.572 | 41.624 | 43.745 | [45.330](specialists/BD/README.md) | 0.840× |
| Familiar | [BH](applications/BH/README.md) | middle | 10 × 2 × 24 × 13 | 3 | 6,240 | 47.084 | 45.579 | 46.687 | [43.483](specialists/BH/README.md) | 0.968× |
| Familiar | [BJ](applications/BJ/README.md) | middle | 72 × 15 × 12 | 2 | 12,960 | 46.020 | 42.635 | 45.660 | [42.113](specialists/BJ/README.md) | 0.926× |
| Familiar | [BO](applications/BO/README.md) | middle | 24 × 12 × 8 × 6 | 3 | 13,824 | 45.918 | 40.386 | 45.011 | [49.036](specialists/BO/README.md) | 0.880× |
| Familiar | [BP](applications/BP/README.md) | middle | 72 × 36 × 24 | 2 | 62,208 | 47.627 | 44.288 | 48.956 | [41.140](specialists/BP/README.md) | 0.930× |
| Familiar | [BQ](applications/BQ/README.md) | middle | 24 × 12 × 6 × 12 | 3 | 20,736 | 47.086 | 42.411 | 48.255 | [43.660](specialists/BQ/README.md) | 0.901× |
| Familiar | [BT](applications/BT/README.md) | middle | 18 × 72 × 9 | 2 | 11,664 | 48.739 | 45.395 | 47.284 | [43.873](specialists/BT/README.md) | 0.931× |
| Familiar | [BU](applications/BU/README.md) | middle | 24 × 6 × 24 × 12 | 3 | 41,472 | 41.649 | 41.259 | 42.748 | [38.762](specialists/BU/README.md) | 0.991× |
| Familiar | [BW](applications/BW/README.md) | middle | 72 × 36 × 24 | 2 | 62,208 | 44.003 | 46.449 | 45.908 | [43.251](specialists/BW/README.md) | 1.056× |
| Familiar | [BY](applications/BY/README.md) | middle | 24 × 8 × 6 × 12 | 3 | 13,824 | 47.037 | 46.486 | 48.354 | [43.091](specialists/BY/README.md) | 0.988× |
| Familiar | [CI](applications/CI/README.md) | middle | 72 × 18 × 72 | 2 | 93,312 | 46.883 | 44.310 | 45.420 | [42.985](specialists/CI/README.md) | 0.945× |
| Familiar | [CJ](applications/CJ/README.md) | middle | 12 × 24 × 8 × 12 | 3 | 27,648 | 46.869 | 42.178 | 44.651 | [39.755](specialists/CJ/README.md) | 0.900× |
| Familiar | [CO](applications/CO/README.md) | middle | 72 × 72 × 12 | 2 | 62,208 | 46.793 | 41.217 | 44.306 | [38.517](specialists/CO/README.md) | 0.881× |
| Familiar | [CR](applications/CR/README.md) | middle | 12 × 24 × 9 × 5 | 3 | 12,960 | 44.147 | 40.108 | 45.174 | [42.146](specialists/CR/README.md) | 0.909× |
| Familiar | [D](applications/D/README.md) | large | 300 × 38 × 75 | 0 | 855,000 | 59.070 | 244.703 | 48.077 | [65.772](specialists/D/README.md) | 4.143× |
| Familiar | [G](applications/G/README.md) | large | 72 × 8 × 4 × 3 | 0 | 6,912 | 45.452 | 47.279 | 47.894 | [43.282](specialists/G/README.md) | 1.040× |
| Familiar | [R](applications/R/README.md) | large | 300 × 150 × 75 | 0 | 3,375,000 | 44.099 | 660.574 | 53.634 | [51.091](specialists/R/README.md) | 14.979× |
| Familiar | [V](applications/V/README.md) | large | 72 × 36 × 24 × 18 | 0 | 1,119,744 | 56.267 | 330.699 | 52.294 | [50.324](specialists/V/README.md) | 5.877× |
| Familiar | [AA](applications/AA/README.md) | large | 300 × 75 × 38 | 0 | 855,000 | 49.460 | 170.669 | 45.357 | [43.227](specialists/AA/README.md) | 3.451× |
| Familiar | [AE](applications/AE/README.md) | large | 72 × 18 × 9 × 9 | 0 | 104,976 | 46.345 | 70.064 | 47.815 | [41.433](specialists/AE/README.md) | 1.512× |
| Familiar | [AM](applications/AM/README.md) | large | 300 × 97 × 96 | 2 | 2,793,600 | 51.587 | 45.996 | 49.023 | [43.580](specialists/AM/README.md) | 0.892× |
| Familiar | [AN](applications/AN/README.md) | large | 72 × 8 × 5 × 44 | 3 | 126,720 | 46.727 | 43.482 | 44.307 | [44.127](specialists/AN/README.md) | 0.931× |
| Familiar | [AS](applications/AS/README.md) | large | 300 × 163 × 42 | 2 | 2,053,800 | 46.318 | 43.138 | 46.323 | [45.067](specialists/AS/README.md) | 0.931× |
| Familiar | [AY](applications/AY/README.md) | large | 24 × 72 × 12 × 6 | 3 | 124,416 | 47.044 | 43.769 | 47.019 | [43.493](specialists/AY/README.md) | 0.930× |
| Familiar | [BD](applications/BD/README.md) | large | 300 × 76 × 50 | 2 | 1,140,000 | 48.834 | 43.329 | 45.865 | [41.309](specialists/BD/README.md) | 0.887× |
| Familiar | [BH](applications/BH/README.md) | large | 26 × 6 × 72 × 46 | 3 | 516,672 | 47.146 | 41.767 | 50.423 | [48.892](specialists/BH/README.md) | 0.886× |
| Familiar | [BJ](applications/BJ/README.md) | large | 300 × 15 × 12 | 2 | 54,000 | 51.236 | 46.270 | 51.827 | [50.335](specialists/BJ/README.md) | 0.903× |
| Familiar | [BO](applications/BO/README.md) | large | 72 × 36 × 24 × 18 | 3 | 1,119,744 | 48.755 | 52.426 | 48.885 | [44.346](specialists/BO/README.md) | 1.075× |
| Familiar | [BP](applications/BP/README.md) | large | 300 × 150 × 100 | 2 | 4,500,000 | 50.315 | 233.270 | 53.386 | [45.397](specialists/BP/README.md) | 4.636× |
| Familiar | [BQ](applications/BQ/README.md) | large | 72 × 36 × 18 × 36 | 3 | 1,679,616 | 45.525 | 53.710 | 48.744 | [42.091](specialists/BQ/README.md) | 1.180× |
| Familiar | [BT](applications/BT/README.md) | large | 36 × 300 × 18 | 2 | 194,400 | 49.412 | 54.330 | 46.037 | [40.710](specialists/BT/README.md) | 1.100× |
| Familiar | [BU](applications/BU/README.md) | large | 72 × 18 × 72 × 36 | 3 | 3,359,232 | 48.167 | 48.622 | 49.257 | [44.211](specialists/BU/README.md) | 1.009× |
| Familiar | [BW](applications/BW/README.md) | large | 300 × 150 × 100 | 2 | 4,500,000 | 50.801 | 484.934 | 53.816 | [46.228](specialists/BW/README.md) | 9.546× |
| Familiar | [BY](applications/BY/README.md) | large | 72 × 24 × 18 × 36 | 3 | 1,119,744 | 58.871 | 97.993 | 51.289 | [47.466](specialists/BY/README.md) | 1.665× |
| Familiar | [CI](applications/CI/README.md) | large | 300 × 75 × 300 | 2 | 6,750,000 | 49.183 | 70.892 | 51.739 | [47.585](specialists/CI/README.md) | 1.441× |
| Familiar | [CJ](applications/CJ/README.md) | large | 36 × 72 × 24 × 36 | 3 | 2,239,488 | 46.786 | 45.291 | 48.479 | [43.684](specialists/CJ/README.md) | 0.968× |
| Familiar | [CO](applications/CO/README.md) | large | 300 × 300 × 12 | 2 | 1,080,000 | 48.804 | 62.221 | 46.545 | [44.541](specialists/CO/README.md) | 1.275× |
| Familiar | [CR](applications/CR/README.md) | large | 36 × 72 × 27 × 7 | 3 | 489,888 | 49.762 | 45.189 | 48.125 | [43.961](specialists/CR/README.md) | 0.908× |

## Pass 2 medians in milliseconds

The choices column counts all possible tuples before filtering. A row filter inside an early loop can avoid many inner iterations even in D. The job links give the formula’s meaning. The X links describe the manual algorithm.

| Set | Job | Size | Table lengths | Filters | Choices | A | D | U | X | D/A |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Reserved | [D](new/D/README.md) | small | 4 × 1 × 2 × 1 | 0 | 8 | 45.588 | 42.031 | 46.481 | — | 0.922× |
| Reserved | [G](new/G/README.md) | small | 4 × 1 × 2 × 2 | 3 | 16 | 43.334 | 45.056 | 46.019 | — | 1.040× |
| Reserved | [R](new/R/README.md) | small | 4 × 2 × 2 | 2 | 16 | 44.813 | 39.420 | 45.656 | — | 0.880× |
| Reserved | [V](new/V/README.md) | small | 4 × 3 × 2 × 3 | 3 | 72 | 47.781 | 37.887 | 48.874 | — | 0.793× |
| Reserved | [AA](new/AA/README.md) | small | 4 × 2 × 1 × 1 | 0 | 8 | 42.582 | 40.120 | 42.918 | — | 0.942× |
| Reserved | [AE](new/AE/README.md) | small | 4 × 3 × 1 × 2 | 3 | 24 | 39.587 | 39.008 | 41.867 | — | 0.985× |
| Reserved | [AM](new/AM/README.md) | small | 1 × 4 × 3 | 2 | 12 | 44.813 | 43.655 | 48.868 | — | 0.974× |
| Reserved | [AN](new/AN/README.md) | small | 4 × 4 × 1 × 4 | 3 | 64 | 46.126 | 43.972 | 42.784 | — | 0.953× |
| Reserved | [AS](new/AS/README.md) | small | 4 × 1 × 1 × 2 | 0 | 8 | 46.302 | 45.512 | 46.484 | — | 0.983× |
| Reserved | [AY](new/AY/README.md) | small | 4 × 1 × 1 × 1 | 3 | 4 | 46.531 | 41.545 | 45.569 | — | 0.893× |
| Reserved | [BD](new/BD/README.md) | small | 4 × 1 × 1 | 2 | 4 | 48.087 | 48.734 | 52.672 | — | 1.013× |
| Reserved | [BH](new/BH/README.md) | small | 4 × 3 × 4 × 4 | 3 | 192 | 44.642 | 42.747 | 46.597 | — | 0.958× |
| Reserved | [BJ](new/BJ/README.md) | small | 4 × 4 × 4 × 4 | 0 | 256 | 41.748 | 43.556 | 46.200 | — | 1.043× |
| Reserved | [BO](new/BO/README.md) | small | 2 × 4 × 2 × 1 | 3 | 16 | 42.813 | 41.032 | 38.060 | — | 0.958× |
| Reserved | [BP](new/BP/README.md) | small | 4 × 2 × 2 | 2 | 16 | 44.570 | 43.728 | 48.064 | — | 0.981× |
| Reserved | [BQ](new/BQ/README.md) | small | 4 × 2 × 4 × 4 | 3 | 128 | 46.546 | 42.759 | 49.130 | — | 0.919× |
| Reserved | [BT](new/BT/README.md) | small | 4 × 1 × 1 × 2 | 0 | 8 | 45.367 | 40.680 | 44.025 | — | 0.897× |
| Reserved | [BU](new/BU/README.md) | small | 4 × 1 × 2 × 2 | 3 | 16 | 45.258 | 41.871 | 44.070 | — | 0.925× |
| Reserved | [BW](new/BW/README.md) | small | 4 × 2 × 2 | 2 | 16 | 43.271 | 42.438 | 46.254 | — | 0.981× |
| Reserved | [BY](new/BY/README.md) | small | 4 × 2 × 3 × 4 | 3 | 96 | 43.111 | 40.980 | 43.518 | — | 0.951× |
| Reserved | [CI](new/CI/README.md) | small | 4 × 1 × 1 × 1 | 0 | 4 | 42.922 | 39.543 | 40.276 | — | 0.921× |
| Reserved | [CJ](new/CJ/README.md) | small | 4 × 3 × 2 × 4 | 3 | 96 | 46.210 | 42.720 | 45.551 | — | 0.924× |
| Reserved | [CO](new/CO/README.md) | small | 4 × 4 × 4 | 2 | 64 | 50.053 | 43.633 | 47.563 | — | 0.872× |
| Reserved | [CR](new/CR/README.md) | small | 2 × 4 × 4 × 4 | 3 | 128 | 45.055 | 43.536 | 46.291 | — | 0.966× |
| Reserved | [D](new/D/README.md) | middle | 24 × 3 × 12 × 6 | 0 | 5,184 | 46.612 | 40.728 | 44.267 | — | 0.874× |
| Reserved | [G](new/G/README.md) | middle | 24 × 6 × 8 × 12 | 3 | 13,824 | 45.471 | 44.463 | 46.559 | — | 0.978× |
| Reserved | [R](new/R/README.md) | middle | 72 × 24 × 36 | 2 | 62,208 | 45.675 | 41.899 | 45.356 | — | 0.917× |
| Reserved | [V](new/V/README.md) | middle | 24 × 18 × 12 × 16 | 3 | 82,944 | 48.610 | 40.578 | 43.063 | — | 0.835× |
| Reserved | [AA](new/AA/README.md) | middle | 24 × 12 × 6 × 3 | 0 | 5,184 | 40.387 | 42.259 | 44.906 | — | 1.046× |
| Reserved | [AE](new/AE/README.md) | middle | 24 × 13 × 2 × 5 | 3 | 3,120 | 43.324 | 45.158 | 43.114 | — | 1.042× |
| Reserved | [AM](new/AM/README.md) | middle | 12 × 72 × 54 | 2 | 46,656 | 48.222 | 47.588 | 49.533 | — | 0.987× |
| Reserved | [AN](new/AN/README.md) | middle | 24 × 8 × 6 × 6 | 3 | 6,912 | 42.357 | 43.601 | 45.891 | — | 1.029× |
| Reserved | [AS](new/AS/README.md) | middle | 24 × 6 × 3 × 12 | 0 | 5,184 | 44.237 | 41.812 | 42.429 | — | 0.945× |
| Reserved | [AY](new/AY/README.md) | middle | 24 × 12 × 6 × 3 | 3 | 5,184 | 46.706 | 42.781 | 42.111 | — | 0.916× |
| Reserved | [BD](new/BD/README.md) | middle | 72 × 9 × 12 | 2 | 7,776 | 49.876 | 42.708 | 46.399 | — | 0.856× |
| Reserved | [BH](new/BH/README.md) | middle | 24 × 13 × 11 × 10 | 3 | 34,320 | 45.373 | 40.502 | 43.432 | — | 0.893× |
| Reserved | [BJ](new/BJ/README.md) | middle | 24 × 12 × 6 × 4 | 0 | 6,912 | 45.653 | 40.338 | 52.176 | — | 0.884× |
| Reserved | [BO](new/BO/README.md) | middle | 12 × 24 × 8 × 6 | 3 | 13,824 | 48.073 | 46.338 | 47.967 | — | 0.964× |
| Reserved | [BP](new/BP/README.md) | middle | 72 × 36 × 24 | 2 | 62,208 | 42.128 | 47.363 | 44.681 | — | 1.124× |
| Reserved | [BQ](new/BQ/README.md) | middle | 24 × 12 × 12 × 18 | 3 | 62,208 | 44.846 | 44.290 | 45.200 | — | 0.988× |
| Reserved | [BT](new/BT/README.md) | middle | 24 × 3 × 2 × 5 | 0 | 720 | 39.322 | 35.676 | 38.608 | — | 0.907× |
| Reserved | [BU](new/BU/README.md) | middle | 24 × 6 × 4 × 6 | 3 | 3,456 | 44.216 | 39.660 | 43.137 | — | 0.897× |
| Reserved | [BW](new/BW/README.md) | middle | 72 × 36 × 24 | 2 | 62,208 | 50.521 | 45.410 | 50.536 | — | 0.899× |
| Reserved | [BY](new/BY/README.md) | middle | 24 × 12 × 9 × 12 | 3 | 31,104 | 47.066 | 42.635 | 44.561 | — | 0.906× |
| Reserved | [CI](new/CI/README.md) | middle | 24 × 6 × 4 × 3 | 0 | 1,728 | 39.680 | 43.526 | 43.158 | — | 1.097× |
| Reserved | [CJ](new/CJ/README.md) | middle | 24 × 15 × 12 × 6 | 3 | 25,920 | 43.563 | 41.758 | 46.327 | — | 0.959× |
| Reserved | [CO](new/CO/README.md) | middle | 72 × 18 × 72 | 2 | 93,312 | 43.825 | 45.639 | 42.371 | — | 1.041× |
| Reserved | [CR](new/CR/README.md) | middle | 8 × 8 × 24 × 24 | 3 | 36,864 | 44.922 | 39.764 | 43.360 | — | 0.885× |
| Reserved | [D](new/D/README.md) | large | 72 × 9 × 36 × 18 | 0 | 419,904 | 45.356 | 100.337 | 49.310 | — | 2.212× |
| Reserved | [G](new/G/README.md) | large | 72 × 18 × 24 × 36 | 3 | 1,119,744 | 49.346 | 45.706 | 47.483 | — | 0.926× |
| Reserved | [R](new/R/README.md) | large | 300 × 100 × 150 | 2 | 4,500,000 | 58.981 | 310.871 | 47.883 | — | 5.271× |
| Reserved | [V](new/V/README.md) | large | 72 × 54 × 36 × 48 | 3 | 6,718,464 | 44.561 | 125.022 | 52.072 | — | 2.806× |
| Reserved | [AA](new/AA/README.md) | large | 72 × 36 × 18 × 9 | 0 | 419,904 | 57.185 | 121.996 | 50.675 | — | 2.133× |
| Reserved | [AE](new/AE/README.md) | large | 72 × 59 × 7 × 15 | 3 | 446,040 | 46.664 | 42.235 | 41.369 | — | 0.905× |
| Reserved | [AM](new/AM/README.md) | large | 50 × 300 × 225 | 2 | 3,375,000 | 58.260 | 262.173 | 60.508 | — | 4.500× |
| Reserved | [AN](new/AN/README.md) | large | 72 × 8 × 18 × 6 | 3 | 62,208 | 50.093 | 42.674 | 52.030 | — | 0.852× |
| Reserved | [AS](new/AS/README.md) | large | 72 × 18 × 9 × 36 | 0 | 419,904 | 49.064 | 80.841 | 47.686 | — | 1.648× |
| Reserved | [AY](new/AY/README.md) | large | 72 × 33 × 18 × 9 | 3 | 384,912 | 43.069 | 47.468 | 45.992 | — | 1.102× |
| Reserved | [BD](new/BD/README.md) | large | 300 × 38 × 50 | 2 | 570,000 | 45.746 | 73.197 | 46.651 | — | 1.600× |
| Reserved | [BH](new/BH/README.md) | large | 72 × 41 × 11 × 10 | 3 | 324,720 | 43.861 | 45.393 | 45.343 | — | 1.035× |
| Reserved | [BJ](new/BJ/README.md) | large | 72 × 12 × 6 × 4 | 0 | 20,736 | 47.714 | 47.488 | 42.425 | — | 0.995× |
| Reserved | [BO](new/BO/README.md) | large | 36 × 72 × 24 × 18 | 3 | 1,119,744 | 44.033 | 47.523 | 44.539 | — | 1.079× |
| Reserved | [BP](new/BP/README.md) | large | 300 × 150 × 100 | 2 | 4,500,000 | 61.447 | 362.471 | 46.570 | — | 5.899× |
| Reserved | [BQ](new/BQ/README.md) | large | 72 × 36 × 12 × 18 | 3 | 559,872 | 47.926 | 54.249 | 42.689 | — | 1.132× |
| Reserved | [BT](new/BT/README.md) | large | 72 × 5 × 3 × 9 | 0 | 9,720 | 46.624 | 47.754 | 47.514 | — | 1.024× |
| Reserved | [BU](new/BU/README.md) | large | 72 × 18 × 10 × 18 | 3 | 233,280 | 47.064 | 42.489 | 47.119 | — | 0.903× |
| Reserved | [BW](new/BW/README.md) | large | 300 × 150 × 100 | 2 | 4,500,000 | 60.862 | 211.435 | 47.969 | — | 3.474× |
| Reserved | [BY](new/BY/README.md) | large | 72 × 36 × 18 × 36 | 3 | 1,679,616 | 44.353 | 49.116 | 43.350 | — | 1.107× |
| Reserved | [CI](new/CI/README.md) | large | 72 × 18 × 12 × 9 | 0 | 139,968 | 45.300 | 63.904 | 53.542 | — | 1.411× |
| Reserved | [CJ](new/CJ/README.md) | large | 72 × 45 × 36 × 6 | 3 | 699,840 | 45.853 | 38.106 | 48.765 | — | 0.831× |
| Reserved | [CO](new/CO/README.md) | large | 300 × 18 × 300 | 2 | 1,620,000 | 49.672 | 70.917 | 46.807 | — | 1.428× |
| Reserved | [CR](new/CR/README.md) | large | 24 × 24 × 72 × 52 | 3 | 2,156,544 | 48.461 | 43.107 | 47.157 | — | 0.890× |
| Familiar | [D](applications/D/README.md) | small | 4 × 1 × 1 | 0 | 4 | 43.934 | 43.959 | 44.673 | [39.854](specialists/D/README.md) | 1.001× |
| Familiar | [G](applications/G/README.md) | small | 4 × 2 × 1 × 1 | 0 | 8 | 44.777 | 44.658 | 46.534 | [44.515](specialists/G/README.md) | 0.997× |
| Familiar | [R](applications/R/README.md) | small | 4 × 2 × 1 | 0 | 8 | 50.192 | 43.019 | 42.782 | [41.989](specialists/R/README.md) | 0.857× |
| Familiar | [V](applications/V/README.md) | small | 4 × 2 × 2 × 1 | 0 | 16 | 45.013 | 39.958 | 43.721 | [42.854](specialists/V/README.md) | 0.888× |
| Familiar | [AA](applications/AA/README.md) | small | 4 × 1 × 1 | 0 | 4 | 46.385 | 44.394 | 51.518 | [38.662](specialists/AA/README.md) | 0.957× |
| Familiar | [AE](applications/AE/README.md) | small | 4 × 1 × 1 × 1 | 0 | 4 | 45.016 | 44.794 | 44.943 | [42.604](specialists/AE/README.md) | 0.995× |
| Familiar | [AM](applications/AM/README.md) | small | 4 × 3 × 2 | 2 | 24 | 44.802 | 39.549 | 41.794 | [38.387](specialists/AM/README.md) | 0.883× |
| Familiar | [AN](applications/AN/README.md) | small | 4 × 4 × 4 × 3 | 3 | 192 | 44.415 | 38.052 | 42.916 | [39.106](specialists/AN/README.md) | 0.857× |
| Familiar | [AS](applications/AS/README.md) | small | 4 × 4 × 4 | 2 | 64 | 44.693 | 38.935 | 43.639 | [40.245](specialists/AS/README.md) | 0.871× |
| Familiar | [AY](applications/AY/README.md) | small | 2 × 4 × 1 × 4 | 3 | 32 | 47.056 | 45.948 | 49.640 | [45.639](specialists/AY/README.md) | 0.976× |
| Familiar | [BD](applications/BD/README.md) | small | 4 × 2 × 1 | 2 | 8 | 47.088 | 43.390 | 47.767 | [43.302](specialists/BD/README.md) | 0.921× |
| Familiar | [BH](applications/BH/README.md) | small | 4 × 1 × 4 × 3 | 3 | 48 | 43.296 | 41.875 | 40.384 | [39.421](specialists/BH/README.md) | 0.967× |
| Familiar | [BJ](applications/BJ/README.md) | small | 4 × 3 × 4 | 2 | 48 | 45.089 | 40.482 | 45.759 | [40.866](specialists/BJ/README.md) | 0.898× |
| Familiar | [BO](applications/BO/README.md) | small | 4 × 2 × 2 × 1 | 3 | 16 | 42.776 | 47.173 | 46.457 | [43.227](specialists/BO/README.md) | 1.103× |
| Familiar | [BP](applications/BP/README.md) | small | 4 × 2 × 2 | 2 | 16 | 45.832 | 39.781 | 44.976 | [40.904](specialists/BP/README.md) | 0.868× |
| Familiar | [BQ](applications/BQ/README.md) | small | 4 × 2 × 1 × 2 | 3 | 16 | 42.270 | 39.498 | 43.322 | [39.400](specialists/BQ/README.md) | 0.934× |
| Familiar | [BT](applications/BT/README.md) | small | 4 × 4 × 2 | 2 | 32 | 43.463 | 41.690 | 43.484 | [43.353](specialists/BT/README.md) | 0.959× |
| Familiar | [BU](applications/BU/README.md) | small | 4 × 1 × 4 × 2 | 3 | 32 | 53.507 | 38.917 | 54.514 | [42.473](specialists/BU/README.md) | 0.727× |
| Familiar | [BW](applications/BW/README.md) | small | 4 × 2 × 2 | 2 | 16 | 43.810 | 40.089 | 42.329 | [41.354](specialists/BW/README.md) | 0.915× |
| Familiar | [BY](applications/BY/README.md) | small | 4 × 2 × 1 × 2 | 3 | 16 | 44.916 | 42.200 | 44.339 | [39.635](specialists/BY/README.md) | 0.940× |
| Familiar | [CI](applications/CI/README.md) | small | 4 × 1 × 4 | 2 | 16 | 42.594 | 38.472 | 43.271 | [41.677](specialists/CI/README.md) | 0.903× |
| Familiar | [CJ](applications/CJ/README.md) | small | 2 × 4 × 2 × 2 | 3 | 32 | 42.590 | 42.424 | 46.722 | [42.281](specialists/CJ/README.md) | 0.996× |
| Familiar | [CO](applications/CO/README.md) | small | 4 × 4 × 4 | 2 | 64 | 48.528 | 40.459 | 45.452 | [40.273](specialists/CO/README.md) | 0.834× |
| Familiar | [CR](applications/CR/README.md) | small | 2 × 4 × 3 × 3 | 3 | 72 | 47.565 | 45.439 | 43.138 | [39.571](specialists/CR/README.md) | 0.955× |
| Familiar | [D](applications/D/README.md) | middle | 72 × 9 × 18 | 0 | 11,664 | 44.962 | 41.912 | 44.884 | [41.211](specialists/D/README.md) | 0.932× |
| Familiar | [G](applications/G/README.md) | middle | 24 × 4 × 2 × 2 | 0 | 384 | 46.504 | 45.300 | 45.503 | [44.241](specialists/G/README.md) | 0.974× |
| Familiar | [R](applications/R/README.md) | middle | 72 × 36 × 18 | 0 | 46,656 | 57.875 | 49.479 | 44.027 | [44.686](specialists/R/README.md) | 0.855× |
| Familiar | [V](applications/V/README.md) | middle | 24 × 12 × 8 × 6 | 0 | 13,824 | 50.190 | 44.585 | 46.829 | [42.686](specialists/V/README.md) | 0.888× |
| Familiar | [AA](applications/AA/README.md) | middle | 72 × 18 × 9 | 0 | 11,664 | 43.078 | 44.099 | 43.903 | [43.904](specialists/AA/README.md) | 1.024× |
| Familiar | [AE](applications/AE/README.md) | middle | 24 × 6 × 3 × 3 | 0 | 1,296 | 46.516 | 38.163 | 47.037 | [42.374](specialists/AE/README.md) | 0.820× |
| Familiar | [AM](applications/AM/README.md) | middle | 72 × 21 × 22 | 2 | 33,264 | 42.090 | 36.447 | 40.201 | [39.919](specialists/AM/README.md) | 0.866× |
| Familiar | [AN](applications/AN/README.md) | middle | 24 × 8 × 5 × 16 | 3 | 15,360 | 44.162 | 37.992 | 42.709 | [40.231](specialists/AN/README.md) | 0.860× |
| Familiar | [AS](applications/AS/README.md) | middle | 72 × 42 × 14 | 2 | 42,336 | 45.904 | 40.598 | 43.768 | [41.122](specialists/AS/README.md) | 0.884× |
| Familiar | [AY](applications/AY/README.md) | middle | 8 × 24 × 4 × 4 | 3 | 3,072 | 46.802 | 43.928 | 45.642 | [45.694](specialists/AY/README.md) | 0.939× |
| Familiar | [BD](applications/BD/README.md) | middle | 72 × 18 × 12 | 2 | 15,552 | 46.402 | 43.983 | 46.324 | [44.458](specialists/BD/README.md) | 0.948× |
| Familiar | [BH](applications/BH/README.md) | middle | 10 × 2 × 24 × 13 | 3 | 6,240 | 44.570 | 42.444 | 43.011 | [42.510](specialists/BH/README.md) | 0.952× |
| Familiar | [BJ](applications/BJ/README.md) | middle | 72 × 15 × 12 | 2 | 12,960 | 50.282 | 43.029 | 45.755 | [39.641](specialists/BJ/README.md) | 0.856× |
| Familiar | [BO](applications/BO/README.md) | middle | 24 × 12 × 8 × 6 | 3 | 13,824 | 49.893 | 47.005 | 51.245 | [49.308](specialists/BO/README.md) | 0.942× |
| Familiar | [BP](applications/BP/README.md) | middle | 72 × 36 × 24 | 2 | 62,208 | 45.436 | 41.551 | 46.287 | [43.462](specialists/BP/README.md) | 0.914× |
| Familiar | [BQ](applications/BQ/README.md) | middle | 24 × 12 × 6 × 12 | 3 | 20,736 | 42.632 | 41.593 | 44.275 | [41.716](specialists/BQ/README.md) | 0.976× |
| Familiar | [BT](applications/BT/README.md) | middle | 18 × 72 × 9 | 2 | 11,664 | 41.673 | 44.565 | 47.589 | [46.515](specialists/BT/README.md) | 1.069× |
| Familiar | [BU](applications/BU/README.md) | middle | 24 × 6 × 24 × 12 | 3 | 41,472 | 39.284 | 40.216 | 43.308 | [37.682](specialists/BU/README.md) | 1.024× |
| Familiar | [BW](applications/BW/README.md) | middle | 72 × 36 × 24 | 2 | 62,208 | 43.997 | 47.763 | 46.143 | [44.288](specialists/BW/README.md) | 1.086× |
| Familiar | [BY](applications/BY/README.md) | middle | 24 × 8 × 6 × 12 | 3 | 13,824 | 42.851 | 40.533 | 43.338 | [41.913](specialists/BY/README.md) | 0.946× |
| Familiar | [CI](applications/CI/README.md) | middle | 72 × 18 × 72 | 2 | 93,312 | 47.901 | 43.259 | 46.873 | [44.287](specialists/CI/README.md) | 0.903× |
| Familiar | [CJ](applications/CJ/README.md) | middle | 12 × 24 × 8 × 12 | 3 | 27,648 | 40.911 | 36.105 | 43.320 | [39.723](specialists/CJ/README.md) | 0.883× |
| Familiar | [CO](applications/CO/README.md) | middle | 72 × 72 × 12 | 2 | 62,208 | 42.831 | 40.055 | 41.444 | [41.478](specialists/CO/README.md) | 0.935× |
| Familiar | [CR](applications/CR/README.md) | middle | 12 × 24 × 9 × 5 | 3 | 12,960 | 47.753 | 47.308 | 44.757 | [44.271](specialists/CR/README.md) | 0.991× |
| Familiar | [D](applications/D/README.md) | large | 300 × 38 × 75 | 0 | 855,000 | 44.961 | 217.806 | 58.587 | [39.645](specialists/D/README.md) | 4.844× |
| Familiar | [G](applications/G/README.md) | large | 72 × 8 × 4 × 3 | 0 | 6,912 | 48.431 | 50.811 | 47.900 | [44.681](specialists/G/README.md) | 1.049× |
| Familiar | [R](applications/R/README.md) | large | 300 × 150 × 75 | 0 | 3,375,000 | 46.858 | 490.618 | 46.578 | [45.961](specialists/R/README.md) | 10.470× |
| Familiar | [V](applications/V/README.md) | large | 72 × 36 × 24 × 18 | 0 | 1,119,744 | 51.398 | 240.230 | 52.693 | [50.238](specialists/V/README.md) | 4.674× |
| Familiar | [AA](applications/AA/README.md) | large | 300 × 75 × 38 | 0 | 855,000 | 49.000 | 138.675 | 51.587 | [51.060](specialists/AA/README.md) | 2.830× |
| Familiar | [AE](applications/AE/README.md) | large | 72 × 18 × 9 × 9 | 0 | 104,976 | 43.676 | 54.964 | 41.972 | [44.883](specialists/AE/README.md) | 1.258× |
| Familiar | [AM](applications/AM/README.md) | large | 300 × 97 × 96 | 2 | 2,793,600 | 44.604 | 43.988 | 47.091 | [44.922](specialists/AM/README.md) | 0.986× |
| Familiar | [AN](applications/AN/README.md) | large | 72 × 8 × 5 × 44 | 3 | 126,720 | 44.940 | 40.882 | 46.368 | [42.604](specialists/AN/README.md) | 0.910× |
| Familiar | [AS](applications/AS/README.md) | large | 300 × 163 × 42 | 2 | 2,053,800 | 46.729 | 42.542 | 44.968 | [44.492](specialists/AS/README.md) | 0.910× |
| Familiar | [AY](applications/AY/README.md) | large | 24 × 72 × 12 × 6 | 3 | 124,416 | 44.437 | 43.862 | 44.219 | [42.591](specialists/AY/README.md) | 0.987× |
| Familiar | [BD](applications/BD/README.md) | large | 300 × 76 × 50 | 2 | 1,140,000 | 44.296 | 44.915 | 48.167 | [41.762](specialists/BD/README.md) | 1.014× |
| Familiar | [BH](applications/BH/README.md) | large | 26 × 6 × 72 × 46 | 3 | 516,672 | 44.506 | 38.159 | 43.043 | [38.567](specialists/BH/README.md) | 0.857× |
| Familiar | [BJ](applications/BJ/README.md) | large | 300 × 15 × 12 | 2 | 54,000 | 47.027 | 42.323 | 52.583 | [44.344](specialists/BJ/README.md) | 0.900× |
| Familiar | [BO](applications/BO/README.md) | large | 72 × 36 × 24 × 18 | 3 | 1,119,744 | 48.103 | 47.863 | 43.945 | [47.694](specialists/BO/README.md) | 0.995× |
| Familiar | [BP](applications/BP/README.md) | large | 300 × 150 × 100 | 2 | 4,500,000 | 54.432 | 171.459 | 45.910 | [47.110](specialists/BP/README.md) | 3.150× |
| Familiar | [BQ](applications/BQ/README.md) | large | 72 × 36 × 18 × 36 | 3 | 1,679,616 | 43.499 | 47.596 | 42.472 | [41.909](specialists/BQ/README.md) | 1.094× |
| Familiar | [BT](applications/BT/README.md) | large | 36 × 300 × 18 | 2 | 194,400 | 47.308 | 53.620 | 48.412 | [40.269](specialists/BT/README.md) | 1.133× |
| Familiar | [BU](applications/BU/README.md) | large | 72 × 18 × 72 × 36 | 3 | 3,359,232 | 44.797 | 45.296 | 42.721 | [44.421](specialists/BU/README.md) | 1.011× |
| Familiar | [BW](applications/BW/README.md) | large | 300 × 150 × 100 | 2 | 4,500,000 | 47.339 | 396.184 | 49.013 | [48.478](specialists/BW/README.md) | 8.369× |
| Familiar | [BY](applications/BY/README.md) | large | 72 × 24 × 18 × 36 | 3 | 1,119,744 | 42.697 | 75.646 | 48.304 | [53.601](specialists/BY/README.md) | 1.772× |
| Familiar | [CI](applications/CI/README.md) | large | 300 × 75 × 300 | 2 | 6,750,000 | 52.209 | 62.536 | 52.113 | [42.618](specialists/CI/README.md) | 1.198× |
| Familiar | [CJ](applications/CJ/README.md) | large | 36 × 72 × 24 × 36 | 3 | 2,239,488 | 43.723 | 46.429 | 40.010 | [46.666](specialists/CJ/README.md) | 1.062× |
| Familiar | [CO](applications/CO/README.md) | large | 300 × 300 × 12 | 2 | 1,080,000 | 42.947 | 50.698 | 47.907 | [43.737](specialists/CO/README.md) | 1.180× |
| Familiar | [CR](applications/CR/README.md) | large | 36 × 72 × 27 × 7 | 3 | 489,888 | 48.199 | 42.916 | 46.436 | [45.802](specialists/CR/README.md) | 0.890× |
