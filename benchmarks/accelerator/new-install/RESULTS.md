# First reply after installing a local wheel

Each interpreter ran 20 paired jobs in 100 fresh environments. Eighty installed the wheel. Every method then served the same job again in another interpreter. The [study plan](PLAN.md) specifies the balanced orders and clock boundaries. Median times are in milliseconds. Each row uses five seeds.

**A new environment can share warm operating-system caches.** Python, the installer and the native binary may already have executed. These observations cannot establish first-ever binary execution or a cold disk.

Package revision `31494d26b5f4394cef64af07afc89eb3b41cfd9e`. Registration digest `82674c6298a59f4c7085b09ff675fb7f92cf60cfb41bdfc79de79596e7d8397a`.

- CPython 3.13.18, macOS 27.3 arm64, pip 26.2.2. `speedups_lab-0.21.0-cp313-cp313-macosx_11_0_arm64.whl` has SHA-256 `583670f2abe81266d80e2cac27c6e6b6200644f070210766d1d34ad28d6da0d1`.
- CPython 3.15.3, macOS 27.3 arm64, pip 26.3. `speedups_lab-0.21.0-cp315-cp315-macosx_11_0_arm64.whl` has SHA-256 `3454f99cbe2f9bbd77c5fb3dc876cf68c00a76c84d9e3303a98ae0b3dd1003b5`.

## Is one job worth an installation?

Bare is the direct calculation in an empty environment with no pip or package. Compare its launch with a local pip installation plus the first launch using `map_stages` or `map_stages_bundled`. This assumes an environment and installer are available. All raw catalogue lines differ. Shared repeats the product labels that remain after removing the unique record identifiers.

Ratios divide the reference median by the method median before rounding. Above one favors the method. W/T/L counts the method's wins, ties and losses on matching inputs. Add installation components within each observation before taking medians.

| Python | Items | Shape | Method | Bare | Install + first | Ratio | W/T/L |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | 256 | Unique | Portable | 41.01975 | 409.09700 | 0.10027 | 0/0/5 |
| 3.13.18 | 256 | Unique | Bundled | 41.01975 | 459.08100 | 0.08935 | 0/0/5 |
| 3.13.18 | 256 | Shared | Portable | 42.33967 | 405.29254 | 0.10447 | 0/0/5 |
| 3.13.18 | 256 | Shared | Bundled | 42.33967 | 391.34054 | 0.10819 | 0/0/5 |
| 3.13.18 | 131072 | Unique | Portable | 155.75663 | 540.38775 | 0.28823 | 0/0/5 |
| 3.13.18 | 131072 | Unique | Bundled | 155.75663 | 610.79792 | 0.25501 | 0/0/5 |
| 3.13.18 | 131072 | Shared | Portable | 148.67538 | 460.96304 | 0.32253 | 0/0/5 |
| 3.13.18 | 131072 | Shared | Bundled | 148.67538 | 478.09167 | 0.31098 | 0/0/5 |
| 3.15.3 | 256 | Unique | Portable | 34.99533 | 437.05737 | 0.08007 | 0/0/5 |
| 3.15.3 | 256 | Unique | Bundled | 34.99533 | 447.58575 | 0.07819 | 0/0/5 |
| 3.15.3 | 256 | Shared | Portable | 34.95229 | 418.62487 | 0.08349 | 0/0/5 |
| 3.15.3 | 256 | Shared | Bundled | 34.95229 | 443.55287 | 0.07880 | 0/0/5 |
| 3.15.3 | 131072 | Unique | Portable | 150.98921 | 550.23017 | 0.27441 | 0/0/5 |
| 3.15.3 | 131072 | Unique | Bundled | 150.98921 | 577.43679 | 0.26148 | 0/0/5 |
| 3.15.3 | 131072 | Shared | Portable | 145.69671 | 455.85675 | 0.31961 | 0/0/5 |
| 3.15.3 | 131072 | Shared | Bundled | 145.69671 | 476.81221 | 0.30556 | 0/0/5 |

## Including environment and installer creation

Bare pays for a new virtual environment and launch. Each installed arm pays for the virtual environment, pip bootstrap, offline wheel installation and first launch. Direct and Keys are controls. Neither requires the wheel for its calculation.

| Python | Items | Shape | Method | Bare total | Method total | Ratio | W/T/L |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | 256 | Unique | Direct | 130.52113 | 1869.99250 | 0.06980 | 0/0/5 |
| 3.13.18 | 256 | Unique | Keys | 130.52113 | 1905.22200 | 0.06851 | 0/0/5 |
| 3.13.18 | 256 | Unique | Portable | 130.52113 | 1893.18183 | 0.06894 | 0/0/5 |
| 3.13.18 | 256 | Unique | Bundled | 130.52113 | 1910.48721 | 0.06832 | 0/0/5 |
| 3.13.18 | 256 | Shared | Direct | 141.70992 | 1929.06233 | 0.07346 | 0/0/5 |
| 3.13.18 | 256 | Shared | Keys | 141.70992 | 1862.29675 | 0.07609 | 0/0/5 |
| 3.13.18 | 256 | Shared | Portable | 141.70992 | 1948.33163 | 0.07273 | 0/0/5 |
| 3.13.18 | 256 | Shared | Bundled | 141.70992 | 1852.21571 | 0.07651 | 0/0/5 |
| 3.13.18 | 131072 | Unique | Direct | 245.35721 | 1988.72279 | 0.12337 | 0/0/5 |
| 3.13.18 | 131072 | Unique | Keys | 245.35721 | 2018.26688 | 0.12157 | 0/0/5 |
| 3.13.18 | 131072 | Unique | Portable | 245.35721 | 2029.52038 | 0.12089 | 0/0/5 |
| 3.13.18 | 131072 | Unique | Bundled | 245.35721 | 2122.30058 | 0.11561 | 0/0/5 |
| 3.13.18 | 131072 | Shared | Direct | 231.97317 | 2042.31533 | 0.11358 | 0/0/5 |
| 3.13.18 | 131072 | Shared | Keys | 231.97317 | 1888.15754 | 0.12286 | 0/0/5 |
| 3.13.18 | 131072 | Shared | Portable | 231.97317 | 1900.97996 | 0.12203 | 0/0/5 |
| 3.13.18 | 131072 | Shared | Bundled | 231.97317 | 1965.32617 | 0.11803 | 0/0/5 |
| 3.15.3 | 256 | Unique | Direct | 97.96079 | 1927.22471 | 0.05083 | 0/0/5 |
| 3.15.3 | 256 | Unique | Keys | 97.96079 | 1797.01929 | 0.05451 | 0/0/5 |
| 3.15.3 | 256 | Unique | Portable | 97.96079 | 1991.32550 | 0.04919 | 0/0/5 |
| 3.15.3 | 256 | Unique | Bundled | 97.96079 | 1956.42667 | 0.05007 | 0/0/5 |
| 3.15.3 | 256 | Shared | Direct | 99.43479 | 2000.58304 | 0.04970 | 0/0/5 |
| 3.15.3 | 256 | Shared | Keys | 99.43479 | 1865.17338 | 0.05331 | 0/0/5 |
| 3.15.3 | 256 | Shared | Portable | 99.43479 | 1903.50038 | 0.05224 | 0/0/5 |
| 3.15.3 | 256 | Shared | Bundled | 99.43479 | 1931.98992 | 0.05147 | 0/0/5 |
| 3.15.3 | 131072 | Unique | Direct | 217.63817 | 1934.95925 | 0.11248 | 0/0/5 |
| 3.15.3 | 131072 | Unique | Keys | 217.63817 | 2032.81454 | 0.10706 | 0/0/5 |
| 3.15.3 | 131072 | Unique | Portable | 217.63817 | 1976.74367 | 0.11010 | 0/0/5 |
| 3.15.3 | 131072 | Unique | Bundled | 217.63817 | 1996.93912 | 0.10899 | 0/0/5 |
| 3.15.3 | 131072 | Shared | Direct | 209.20058 | 1893.56588 | 0.11048 | 0/0/5 |
| 3.15.3 | 131072 | Shared | Keys | 209.20058 | 1827.67983 | 0.11446 | 0/0/5 |
| 3.15.3 | 131072 | Shared | Portable | 209.20058 | 1837.09283 | 0.11388 | 0/0/5 |
| 3.15.3 | 131072 | Shared | Bundled | 209.20058 | 1909.35121 | 0.10957 | 0/0/5 |

## First launch after installation

Direct, Keys, Portable and Bundled all have the wheel installed. These rows compare launch to complete reply, including input reading. Installation and virtual environment creation are outside these times.

| Python | Items | Shape | Method | Direct ms | Method ms | Ratio | W/T/L |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | 256 | Unique | Keys | 47.85629 | 48.86150 | 0.97943 | 3/0/2 |
| 3.13.18 | 256 | Unique | Portable | 47.85629 | 54.45488 | 0.87882 | 1/0/4 |
| 3.13.18 | 256 | Unique | Bundled | 47.85629 | 93.48600 | 0.51191 | 0/0/5 |
| 3.13.18 | 256 | Shared | Keys | 51.84308 | 47.93950 | 1.08143 | 3/0/2 |
| 3.13.18 | 256 | Shared | Portable | 51.84308 | 43.37025 | 1.19536 | 4/0/1 |
| 3.13.18 | 256 | Shared | Bundled | 51.84308 | 79.35613 | 0.65330 | 0/0/5 |
| 3.13.18 | 131072 | Unique | Keys | 158.38267 | 184.14217 | 0.86011 | 0/0/5 |
| 3.13.18 | 131072 | Unique | Portable | 158.38267 | 191.96629 | 0.82505 | 0/0/5 |
| 3.13.18 | 131072 | Unique | Bundled | 158.38267 | 212.49421 | 0.74535 | 0/0/5 |
| 3.13.18 | 131072 | Shared | Keys | 159.21775 | 91.46896 | 1.74068 | 5/0/0 |
| 3.13.18 | 131072 | Shared | Portable | 159.21775 | 107.22725 | 1.48486 | 5/0/0 |
| 3.13.18 | 131072 | Shared | Bundled | 159.21775 | 118.71600 | 1.34117 | 5/0/0 |
| 3.15.3 | 256 | Unique | Keys | 41.02196 | 43.20229 | 0.94953 | 2/0/3 |
| 3.15.3 | 256 | Unique | Portable | 41.02196 | 42.43487 | 0.96670 | 2/0/3 |
| 3.15.3 | 256 | Unique | Bundled | 41.02196 | 76.76721 | 0.53437 | 0/0/5 |
| 3.15.3 | 256 | Shared | Keys | 45.11496 | 41.19042 | 1.09528 | 3/0/2 |
| 3.15.3 | 256 | Shared | Portable | 45.11496 | 42.31271 | 1.06623 | 3/0/2 |
| 3.15.3 | 256 | Shared | Bundled | 45.11496 | 71.54733 | 0.63056 | 0/0/5 |
| 3.15.3 | 131072 | Unique | Keys | 160.55179 | 180.21738 | 0.89088 | 1/0/4 |
| 3.15.3 | 131072 | Unique | Portable | 160.55179 | 182.08017 | 0.88176 | 2/0/3 |
| 3.15.3 | 131072 | Unique | Bundled | 160.55179 | 199.66092 | 0.80412 | 1/0/4 |
| 3.15.3 | 131072 | Shared | Keys | 154.09737 | 87.88646 | 1.75337 | 5/0/0 |
| 3.15.3 | 131072 | Shared | Portable | 154.09737 | 86.75808 | 1.77617 | 5/0/0 |
| 3.15.3 | 131072 | Shared | Bundled | 154.09737 | 108.40433 | 1.42151 | 4/0/1 |

## Second launch in the same environment

Direct, Keys, Portable and Bundled all have the wheel installed. These rows compare launch to complete reply, including input reading. Installation and virtual environment creation are outside these times.

| Python | Items | Shape | Method | Direct ms | Method ms | Ratio | W/T/L |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | 256 | Unique | Keys | 45.53142 | 37.55412 | 1.21242 | 3/0/2 |
| 3.13.18 | 256 | Unique | Portable | 45.53142 | 39.12917 | 1.16362 | 3/0/2 |
| 3.13.18 | 256 | Unique | Bundled | 45.53142 | 43.98654 | 1.03512 | 3/0/2 |
| 3.13.18 | 256 | Shared | Keys | 38.61254 | 38.26146 | 1.00918 | 3/0/2 |
| 3.13.18 | 256 | Shared | Portable | 38.61254 | 36.31217 | 1.06335 | 4/0/1 |
| 3.13.18 | 256 | Shared | Bundled | 38.61254 | 45.31304 | 0.85213 | 1/0/4 |
| 3.13.18 | 131072 | Unique | Keys | 157.43683 | 182.43938 | 0.86295 | 1/0/4 |
| 3.13.18 | 131072 | Unique | Portable | 157.43683 | 182.69296 | 0.86176 | 0/0/5 |
| 3.13.18 | 131072 | Unique | Bundled | 157.43683 | 170.66142 | 0.92251 | 0/0/5 |
| 3.13.18 | 131072 | Shared | Keys | 154.57746 | 87.46771 | 1.76725 | 5/0/0 |
| 3.13.18 | 131072 | Shared | Portable | 154.57746 | 94.79488 | 1.63065 | 4/0/1 |
| 3.13.18 | 131072 | Shared | Bundled | 154.57746 | 82.58554 | 1.87173 | 5/0/0 |
| 3.15.3 | 256 | Unique | Keys | 35.41333 | 36.47325 | 0.97094 | 3/0/2 |
| 3.15.3 | 256 | Unique | Portable | 35.41333 | 38.21092 | 0.92679 | 2/0/3 |
| 3.15.3 | 256 | Unique | Bundled | 35.41333 | 41.99346 | 0.84331 | 1/0/4 |
| 3.15.3 | 256 | Shared | Keys | 35.80196 | 36.37021 | 0.98438 | 2/0/3 |
| 3.15.3 | 256 | Shared | Portable | 35.80196 | 34.99587 | 1.02303 | 2/0/3 |
| 3.15.3 | 256 | Shared | Bundled | 35.80196 | 42.61346 | 0.84016 | 3/0/2 |
| 3.15.3 | 131072 | Unique | Keys | 158.00342 | 177.27346 | 0.89130 | 1/0/4 |
| 3.15.3 | 131072 | Unique | Portable | 158.00342 | 178.57937 | 0.88478 | 1/0/4 |
| 3.15.3 | 131072 | Unique | Bundled | 158.00342 | 157.67038 | 1.00211 | 1/0/4 |
| 3.15.3 | 131072 | Shared | Keys | 149.67517 | 85.06883 | 1.75946 | 5/0/0 |
| 3.15.3 | 131072 | Shared | Portable | 149.67517 | 84.11258 | 1.77946 | 5/0/0 |
| 3.15.3 | 131072 | Shared | Bundled | 149.67517 | 81.92108 | 1.82707 | 5/0/0 |

## Does the second interpreter start and answer faster?

Each launch starts a new interpreter. The first is the reference. Above one favors the second. The same input file and environment are reused.

| Python | Items | Shape | Method | First | Second | First / second | Second W/T/L |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | 256 | Unique | Bare | 41.01975 | 38.52125 | 1.06486 | 4/0/1 |
| 3.13.18 | 256 | Unique | Direct | 47.85629 | 45.53142 | 1.05106 | 3/0/2 |
| 3.13.18 | 256 | Unique | Keys | 48.86150 | 37.55412 | 1.30110 | 5/0/0 |
| 3.13.18 | 256 | Unique | Portable | 54.45488 | 39.12917 | 1.39167 | 5/0/0 |
| 3.13.18 | 256 | Unique | Bundled | 93.48600 | 43.98654 | 2.12533 | 5/0/0 |
| 3.13.18 | 256 | Shared | Bare | 42.33967 | 36.58725 | 1.15722 | 4/0/1 |
| 3.13.18 | 256 | Shared | Direct | 51.84308 | 38.61254 | 1.34265 | 5/0/0 |
| 3.13.18 | 256 | Shared | Keys | 47.93950 | 38.26146 | 1.25294 | 4/0/1 |
| 3.13.18 | 256 | Shared | Portable | 43.37025 | 36.31217 | 1.19437 | 5/0/0 |
| 3.13.18 | 256 | Shared | Bundled | 79.35613 | 45.31304 | 1.75129 | 5/0/0 |
| 3.13.18 | 131072 | Unique | Bare | 155.75663 | 158.13350 | 0.98497 | 2/0/3 |
| 3.13.18 | 131072 | Unique | Direct | 158.38267 | 157.43683 | 1.00601 | 3/0/2 |
| 3.13.18 | 131072 | Unique | Keys | 184.14217 | 182.43938 | 1.00933 | 5/0/0 |
| 3.13.18 | 131072 | Unique | Portable | 191.96629 | 182.69296 | 1.05076 | 4/0/1 |
| 3.13.18 | 131072 | Unique | Bundled | 212.49421 | 170.66142 | 1.24512 | 5/0/0 |
| 3.13.18 | 131072 | Shared | Bare | 148.67538 | 157.21179 | 0.94570 | 1/0/4 |
| 3.13.18 | 131072 | Shared | Direct | 159.21775 | 154.57746 | 1.03002 | 3/0/2 |
| 3.13.18 | 131072 | Shared | Keys | 91.46896 | 87.46771 | 1.04575 | 3/0/2 |
| 3.13.18 | 131072 | Shared | Portable | 107.22725 | 94.79488 | 1.13115 | 3/0/2 |
| 3.13.18 | 131072 | Shared | Bundled | 118.71600 | 82.58554 | 1.43749 | 5/0/0 |
| 3.15.3 | 256 | Unique | Bare | 34.99533 | 31.92675 | 1.09611 | 4/0/1 |
| 3.15.3 | 256 | Unique | Direct | 41.02196 | 35.41333 | 1.15838 | 3/0/2 |
| 3.15.3 | 256 | Unique | Keys | 43.20229 | 36.47325 | 1.18449 | 5/0/0 |
| 3.15.3 | 256 | Unique | Portable | 42.43487 | 38.21092 | 1.11054 | 3/0/2 |
| 3.15.3 | 256 | Unique | Bundled | 76.76721 | 41.99346 | 1.82808 | 5/0/0 |
| 3.15.3 | 256 | Shared | Bare | 34.95229 | 31.66254 | 1.10390 | 3/0/2 |
| 3.15.3 | 256 | Shared | Direct | 45.11496 | 35.80196 | 1.26013 | 5/0/0 |
| 3.15.3 | 256 | Shared | Keys | 41.19042 | 36.37021 | 1.13253 | 4/0/1 |
| 3.15.3 | 256 | Shared | Portable | 42.31271 | 34.99587 | 1.20908 | 5/0/0 |
| 3.15.3 | 256 | Shared | Bundled | 71.54733 | 42.61346 | 1.67898 | 5/0/0 |
| 3.15.3 | 131072 | Unique | Bare | 150.98921 | 160.96912 | 0.93800 | 1/0/4 |
| 3.15.3 | 131072 | Unique | Direct | 160.55179 | 158.00342 | 1.01613 | 3/0/2 |
| 3.15.3 | 131072 | Unique | Keys | 180.21738 | 177.27346 | 1.01661 | 3/0/2 |
| 3.15.3 | 131072 | Unique | Portable | 182.08017 | 178.57937 | 1.01960 | 1/0/4 |
| 3.15.3 | 131072 | Unique | Bundled | 199.66092 | 157.67038 | 1.26632 | 4/0/1 |
| 3.15.3 | 131072 | Shared | Bare | 145.69671 | 156.11971 | 0.93324 | 0/0/5 |
| 3.15.3 | 131072 | Shared | Direct | 154.09737 | 149.67517 | 1.02955 | 4/0/1 |
| 3.15.3 | 131072 | Shared | Keys | 87.88646 | 85.06883 | 1.03312 | 3/0/2 |
| 3.15.3 | 131072 | Shared | Portable | 86.75808 | 84.11258 | 1.03145 | 3/0/2 |
| 3.15.3 | 131072 | Shared | Bundled | 108.40433 | 81.92108 | 1.32328 | 5/0/0 |

## Setup and nested intervals

Startup ends when the parent receives an early worker signal. It includes script parsing and scheduling. Inner begins after input preparation and includes any Speedups import and computation. Both are nested within launch. Do not add these intervals or add component medians to reconstruct a combined median. Input reading, explicit import and method durations remain available in the raw files.

| Python | Items | Shape | Method | Venv | Bootstrap | Install | Startup 1 | Inner 1 | Startup 2 | Inner 2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | 256 | Unique | Bare | 83.51308 | 0.00000 | 0.00000 | 40.12004 | 0.21263 | 37.70938 | 0.20054 |
| 3.13.18 | 256 | Unique | Direct | 82.74546 | 1407.55742 | 356.52192 | 46.25904 | 0.20871 | 44.67258 | 0.22550 |
| 3.13.18 | 256 | Unique | Keys | 84.65054 | 1453.42100 | 315.71925 | 47.92958 | 0.23137 | 36.77658 | 0.23017 |
| 3.13.18 | 256 | Unique | Portable | 90.15758 | 1400.65142 | 365.61658 | 52.23558 | 0.75017 | 37.88046 | 0.62758 |
| 3.13.18 | 256 | Unique | Bundled | 88.99825 | 1379.50250 | 362.89483 | 58.48529 | 31.13600 | 42.31767 | 1.04438 |
| 3.13.18 | 256 | Shared | Bare | 86.08988 | 0.00000 | 0.00000 | 41.52375 | 0.20742 | 35.82150 | 0.20554 |
| 3.13.18 | 256 | Shared | Direct | 82.24808 | 1445.61137 | 359.74479 | 50.91837 | 0.21254 | 37.76742 | 0.19787 |
| 3.13.18 | 256 | Shared | Keys | 82.81642 | 1387.35529 | 360.78992 | 46.99817 | 0.08971 | 37.55700 | 0.08079 |
| 3.13.18 | 256 | Shared | Portable | 80.90096 | 1439.73096 | 353.13362 | 41.94229 | 0.55375 | 35.33375 | 0.43862 |
| 3.13.18 | 256 | Shared | Bundled | 82.71704 | 1392.75637 | 318.19637 | 43.04275 | 31.74788 | 43.93992 | 0.79392 |
| 3.13.18 | 131072 | Unique | Bare | 86.06488 | 0.00000 | 0.00000 | 45.43354 | 90.73117 | 50.96242 | 89.79450 |
| 3.13.18 | 131072 | Unique | Direct | 90.28633 | 1386.52288 | 351.98158 | 50.43300 | 90.36942 | 49.25400 | 90.78533 |
| 3.13.18 | 131072 | Unique | Keys | 88.28604 | 1400.66608 | 362.80508 | 45.06817 | 116.28554 | 35.65237 | 124.03067 |
| 3.13.18 | 131072 | Unique | Portable | 82.71554 | 1383.52392 | 350.65900 | 53.17742 | 117.81154 | 50.51417 | 115.85179 |
| 3.13.18 | 131072 | Unique | Bundled | 90.16908 | 1421.51450 | 359.86796 | 54.28521 | 127.62538 | 51.65092 | 107.04863 |
| 3.13.18 | 131072 | Shared | Bare | 83.29779 | 0.00000 | 0.00000 | 41.97829 | 89.69429 | 49.63442 | 90.30525 |
| 3.13.18 | 131072 | Shared | Direct | 81.61846 | 1421.99742 | 359.89325 | 53.15129 | 88.42496 | 48.31346 | 87.49917 |
| 3.13.18 | 131072 | Shared | Keys | 89.67808 | 1380.17000 | 356.96483 | 46.45721 | 25.05129 | 47.51192 | 25.50154 |
| 3.13.18 | 131072 | Shared | Portable | 87.87875 | 1395.96483 | 353.73579 | 56.56121 | 30.91217 | 47.86975 | 30.27913 |
| 3.13.18 | 131072 | Shared | Bundled | 80.69729 | 1389.73492 | 371.47300 | 46.74958 | 57.92029 | 43.18567 | 20.02425 |
| 3.15.3 | 256 | Unique | Bare | 61.87533 | 0.00000 | 0.00000 | 33.88458 | 0.22000 | 31.09362 | 0.21300 |
| 3.15.3 | 256 | Unique | Direct | 63.34917 | 1446.83046 | 395.37025 | 39.82550 | 0.21258 | 34.51467 | 0.22925 |
| 3.15.3 | 256 | Unique | Keys | 63.02900 | 1328.33337 | 361.67692 | 42.29450 | 0.23258 | 35.52533 | 0.23700 |
| 3.15.3 | 256 | Unique | Portable | 65.12604 | 1528.53158 | 394.62250 | 41.13154 | 0.71154 | 36.84292 | 0.65583 |
| 3.15.3 | 256 | Unique | Bundled | 67.75271 | 1444.22712 | 371.34571 | 41.80629 | 33.68467 | 39.99971 | 1.06183 |
| 3.15.3 | 256 | Shared | Bare | 62.94571 | 0.00000 | 0.00000 | 33.78746 | 0.19592 | 30.85196 | 0.19371 |
| 3.15.3 | 256 | Shared | Direct | 63.32904 | 1491.37221 | 407.37971 | 44.18058 | 0.20104 | 34.93362 | 0.20617 |
| 3.15.3 | 256 | Shared | Keys | 69.14517 | 1382.65296 | 378.24538 | 40.37938 | 0.08583 | 35.62817 | 0.09100 |
| 3.15.3 | 256 | Shared | Portable | 60.36012 | 1399.78042 | 368.95387 | 41.13008 | 0.50529 | 33.92842 | 0.42967 |
| 3.15.3 | 256 | Shared | Bundled | 73.77383 | 1432.59417 | 372.00554 | 38.35196 | 32.09596 | 41.09921 | 0.79321 |
| 3.15.3 | 131072 | Unique | Bare | 64.53958 | 0.00000 | 0.00000 | 38.74821 | 94.04796 | 44.73721 | 97.72950 |
| 3.15.3 | 131072 | Unique | Direct | 70.91346 | 1352.39950 | 364.94263 | 39.95917 | 96.03667 | 46.47300 | 93.94346 |
| 3.15.3 | 131072 | Unique | Keys | 64.57192 | 1418.78717 | 377.57317 | 44.57546 | 117.09462 | 46.36162 | 115.64496 |
| 3.15.3 | 131072 | Unique | Portable | 67.53542 | 1360.72292 | 367.24904 | 41.04029 | 116.80875 | 46.11492 | 115.98562 |
| 3.15.3 | 131072 | Unique | Bundled | 69.55858 | 1345.82971 | 377.77587 | 44.82842 | 129.17492 | 43.19867 | 98.29054 |
| 3.15.3 | 131072 | Shared | Bare | 64.45479 | 0.00000 | 0.00000 | 33.64583 | 91.82767 | 45.92558 | 93.94050 |
| 3.15.3 | 131072 | Shared | Direct | 64.25183 | 1300.43004 | 372.84129 | 40.14525 | 93.92842 | 40.63900 | 90.73654 |
| 3.15.3 | 131072 | Shared | Keys | 66.13254 | 1312.54713 | 367.07029 | 40.77396 | 27.75679 | 39.11571 | 26.52946 |
| 3.15.3 | 131072 | Shared | Portable | 61.21517 | 1330.73900 | 362.88112 | 40.58346 | 28.38758 | 38.31529 | 28.18108 |
| 3.15.3 | 131072 | Shared | Bundled | 73.38300 | 1335.00933 | 368.40787 | 37.76850 | 51.81121 | 40.23475 | 22.68329 |

