# First answer with two new local helpers

Seven methods ran on 28 catalogue inputs per build, each in a fresh process. All observations here come from this [registered study](PLAN.md). Every input row is distinct. Shared has 16 labels for 256 rows and 128 labels for 131072 rows. Unique keeps one label per row.

**Blocks** is the experimental standalone Python file. File is the earlier portable file. **LeanNative** verifies the native wheel and writes only the extension to disk. Native extracts three files from the same wheel. Zip uses the portable wheel. Direct evaluates both functions on every row. Keys builds a dictionary of prepared labels, normalizes each distinct label and restores order.

Launch includes process creation, reading the input, loading code, all launcher verification, computing the entire reply and required native cleanup. Files are already local and trusted. No installation was needed. Operating-system caches may be warm. Results on these jobs and builds need separate confirmation elsewhere.

Wheel source revision `31494d26b5f4394cef64af07afc89eb3b41cfd9e`. Registration digest `ecfe11f7cdbf776f4e03101cc49c0c731e43e12b61a115e9d5bfeb68bea0f668`.

- CPython 3.13.18 on macOS 27.3 arm64.
- CPython 3.15.3 on macOS 27.3 arm64.

## Primary launch comparisons

Each row uses seven matched jobs. Times are medians in ms. Ratio divides the reference median by the method median. Above one favors the method. W/T/L counts the method’s paired wins, ties and losses. Saved is the median of reference minus method on matching jobs. Negative values indicate a delay. Loss is the largest positive delay or zero when the method never lost. All calculations use raw nanoseconds before rounding.

| Python | Rows | Labels | Method | Reference | Method ms | Ref ms | Ratio | W/T/L | Saved ms | Loss ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | 256 | Unique | Blocks | Direct | 42.37871 | 38.51458 | 0.90882 | 1/0/6 | -4.82442 | 15.67913 |
| 3.13.18 | 256 | Unique | Blocks | Keys | 42.37871 | 46.35633 | 1.09386 | 3/0/4 | -0.86167 | 8.84946 |
| 3.13.18 | 256 | Unique | Blocks | File | 42.37871 | 47.48408 | 1.12047 | 5/0/2 | 4.29146 | 14.53267 |
| 3.13.18 | 256 | Unique | LeanNative | Direct | 78.43500 | 38.51458 | 0.49104 | 0/0/7 | -39.40200 | 46.45862 |
| 3.13.18 | 256 | Unique | LeanNative | Keys | 78.43500 | 46.35633 | 0.59102 | 0/0/7 | -31.64404 | 43.03137 |
| 3.13.18 | 256 | Unique | LeanNative | Native | 78.43500 | 94.16183 | 1.20051 | 7/0/0 | 15.72683 | 0.00000 |
| 3.13.18 | 256 | Shared | Blocks | Direct | 46.45517 | 41.20354 | 0.88695 | 3/0/4 | -2.75042 | 21.79175 |
| 3.13.18 | 256 | Shared | Blocks | Keys | 46.45517 | 41.58867 | 0.89524 | 3/0/4 | -2.67408 | 13.26208 |
| 3.13.18 | 256 | Shared | Blocks | File | 46.45517 | 40.69746 | 0.87606 | 5/0/2 | 0.66533 | 13.67225 |
| 3.13.18 | 256 | Shared | LeanNative | Direct | 80.40050 | 41.20354 | 0.51248 | 0/0/7 | -36.05129 | 69.12154 |
| 3.13.18 | 256 | Shared | LeanNative | Keys | 80.40050 | 41.58867 | 0.51727 | 0/0/7 | -38.85775 | 58.07154 |
| 3.13.18 | 256 | Shared | LeanNative | Native | 80.40050 | 96.21154 | 1.19665 | 6/0/1 | 14.25958 | 9.64571 |
| 3.13.18 | 131072 | Unique | Blocks | Direct | 165.57992 | 164.61996 | 0.99420 | 2/0/5 | -0.67896 | 6.74300 |
| 3.13.18 | 131072 | Unique | Blocks | Keys | 165.57992 | 179.09850 | 1.08164 | 7/0/0 | 9.38296 | 0.00000 |
| 3.13.18 | 131072 | Unique | Blocks | File | 165.57992 | 179.09742 | 1.08164 | 6/0/1 | 20.52258 | 0.61017 |
| 3.13.18 | 131072 | Unique | LeanNative | Direct | 204.66542 | 164.61996 | 0.80434 | 0/0/7 | -43.29838 | 54.28312 |
| 3.13.18 | 131072 | Unique | LeanNative | Keys | 204.66542 | 179.09850 | 0.87508 | 1/0/6 | -27.18663 | 43.71300 |
| 3.13.18 | 131072 | Unique | LeanNative | Native | 204.66542 | 222.11662 | 1.08527 | 6/0/1 | 25.85675 | 0.31833 |
| 3.13.18 | 131072 | Shared | Blocks | Direct | 93.28804 | 158.34925 | 1.69742 | 7/0/0 | 65.06121 | 0.00000 |
| 3.13.18 | 131072 | Shared | Blocks | Keys | 93.28804 | 92.27092 | 0.98910 | 2/0/5 | -2.87671 | 13.87658 |
| 3.13.18 | 131072 | Shared | Blocks | File | 93.28804 | 101.68375 | 1.09000 | 6/0/1 | 5.72483 | 0.76842 |
| 3.13.18 | 131072 | Shared | LeanNative | Direct | 126.32175 | 158.34925 | 1.25354 | 7/0/0 | 33.51133 | 0.00000 |
| 3.13.18 | 131072 | Shared | LeanNative | Keys | 126.32175 | 92.27092 | 0.73044 | 0/0/7 | -38.32912 | 47.64042 |
| 3.13.18 | 131072 | Shared | LeanNative | Native | 126.32175 | 132.31079 | 1.04741 | 6/0/1 | 15.43892 | 1.74350 |
| 3.15.3 | 256 | Unique | Blocks | Direct | 43.12121 | 38.49558 | 0.89273 | 2/0/5 | -1.61250 | 9.58375 |
| 3.15.3 | 256 | Unique | Blocks | Keys | 43.12121 | 36.22446 | 0.84006 | 0/0/7 | -6.02346 | 17.85963 |
| 3.15.3 | 256 | Unique | Blocks | File | 43.12121 | 43.78567 | 1.01541 | 3/0/4 | -1.21108 | 5.83225 |
| 3.15.3 | 256 | Unique | LeanNative | Direct | 75.01054 | 38.49558 | 0.51320 | 0/0/7 | -33.50988 | 41.93083 |
| 3.15.3 | 256 | Unique | LeanNative | Keys | 75.01054 | 36.22446 | 0.48292 | 0/0/7 | -38.22746 | 50.20671 |
| 3.15.3 | 256 | Unique | LeanNative | Native | 75.01054 | 89.39246 | 1.19173 | 7/0/0 | 11.86267 | 0.00000 |
| 3.15.3 | 256 | Shared | Blocks | Direct | 38.06112 | 36.94600 | 0.97070 | 1/0/6 | -1.86888 | 4.68750 |
| 3.15.3 | 256 | Shared | Blocks | Keys | 38.06112 | 38.46842 | 1.01070 | 4/0/3 | 0.11054 | 4.87704 |
| 3.15.3 | 256 | Shared | Blocks | File | 38.06112 | 38.84938 | 1.02071 | 4/0/3 | 1.13138 | 11.54892 |
| 3.15.3 | 256 | Shared | LeanNative | Direct | 72.15417 | 36.94600 | 0.51204 | 0/0/7 | -35.03137 | 42.49500 |
| 3.15.3 | 256 | Shared | LeanNative | Keys | 72.15417 | 38.46842 | 0.53314 | 0/0/7 | -34.49525 | 40.97258 |
| 3.15.3 | 256 | Shared | LeanNative | Native | 72.15417 | 96.20425 | 1.33332 | 7/0/0 | 16.76325 | 0.00000 |
| 3.15.3 | 131072 | Unique | Blocks | Direct | 163.64692 | 158.67442 | 0.96961 | 1/0/6 | -5.93575 | 13.05762 |
| 3.15.3 | 131072 | Unique | Blocks | Keys | 163.64692 | 178.38696 | 1.09007 | 6/0/1 | 18.61767 | 0.37167 |
| 3.15.3 | 131072 | Unique | Blocks | File | 163.64692 | 185.62813 | 1.13432 | 7/0/0 | 22.00092 | 0.00000 |
| 3.15.3 | 131072 | Unique | LeanNative | Direct | 193.99054 | 158.67442 | 0.81795 | 0/0/7 | -34.75217 | 53.53729 |
| 3.15.3 | 131072 | Unique | LeanNative | Keys | 193.99054 | 178.38696 | 0.91957 | 1/0/6 | -13.50038 | 32.37025 |
| 3.15.3 | 131072 | Unique | LeanNative | Native | 193.99054 | 216.20133 | 1.11449 | 7/0/0 | 23.26667 | 0.00000 |
| 3.15.3 | 131072 | Shared | Blocks | Direct | 93.64779 | 154.49958 | 1.64979 | 7/0/0 | 59.96229 | 0.00000 |
| 3.15.3 | 131072 | Shared | Blocks | Keys | 93.64779 | 91.00325 | 0.97176 | 1/0/6 | -2.64454 | 11.96567 |
| 3.15.3 | 131072 | Shared | Blocks | File | 93.64779 | 94.65637 | 1.01077 | 3/0/4 | -1.71112 | 7.16296 |
| 3.15.3 | 131072 | Shared | LeanNative | Direct | 125.38967 | 154.49958 | 1.23216 | 7/0/0 | 31.84058 | 0.00000 |
| 3.15.3 | 131072 | Shared | LeanNative | Keys | 125.38967 | 91.00325 | 0.72576 | 0/0/7 | -34.13542 | 44.97600 |
| 3.15.3 | 131072 | Shared | LeanNative | Native | 125.38967 | 140.11837 | 1.11746 | 7/0/0 | 16.16854 | 0.00000 |

## Launch with LeanNative against Blocks

| Python | Rows | Labels | Method | Reference | Method ms | Ref ms | Ratio | W/T/L | Saved ms | Loss ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | 256 | Unique | LeanNative | Blocks | 78.43500 | 42.37871 | 0.54030 | 0/0/7 | -35.10404 | 41.02246 |
| 3.13.18 | 256 | Shared | LeanNative | Blocks | 80.40050 | 46.45517 | 0.57780 | 0/0/7 | -33.97883 | 47.32979 |
| 3.13.18 | 131072 | Unique | LeanNative | Blocks | 204.66542 | 165.57992 | 0.80903 | 0/0/7 | -36.56958 | 47.66050 |
| 3.13.18 | 131072 | Shared | LeanNative | Blocks | 126.32175 | 93.28804 | 0.73850 | 0/0/7 | -29.82050 | 55.49787 |
| 3.15.3 | 256 | Unique | LeanNative | Blocks | 75.01054 | 43.12121 | 0.57487 | 0/0/7 | -32.34708 | 40.81021 |
| 3.15.3 | 256 | Shared | LeanNative | Blocks | 72.15417 | 38.06112 | 0.52750 | 0/0/7 | -34.07867 | 41.69575 |
| 3.15.3 | 131072 | Unique | LeanNative | Blocks | 193.99054 | 163.64692 | 0.84358 | 0/0/7 | -29.62313 | 40.47967 |
| 3.15.3 | 131072 | Shared | LeanNative | Blocks | 125.38967 | 93.64779 | 0.74685 | 0/0/7 | -33.01033 | 35.55254 |

## Setup and cleanup against each predecessor

Add setup and cleanup within each launch before computing medians. These intervals cover loading the selected helper through map entry and any return through native cleanup. They exclude the interpreter, common input handling and the map call itself. Lazy imports inside that call count toward compute.

| Python | Rows | Labels | Method | Reference | Method ms | Ref ms | Ratio | W/T/L | Saved ms | Loss ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | 256 | Unique | Blocks | File | 1.36046 | 1.57921 | 1.16079 | 7/0/0 | 0.14783 | 0.00000 |
| 3.13.18 | 256 | Unique | LeanNative | Native | 35.96979 | 52.72904 | 1.46593 | 7/0/0 | 16.03412 | 0.00000 |
| 3.13.18 | 256 | Shared | Blocks | File | 1.38292 | 1.45962 | 1.05547 | 6/0/1 | 0.07421 | 0.06050 |
| 3.13.18 | 256 | Shared | LeanNative | Native | 36.73133 | 53.77700 | 1.46406 | 6/0/1 | 16.03254 | 9.22646 |
| 3.13.18 | 131072 | Unique | Blocks | File | 1.47567 | 1.55488 | 1.05368 | 6/0/1 | 0.06042 | 0.03850 |
| 3.13.18 | 131072 | Unique | LeanNative | Native | 40.49225 | 55.93071 | 1.38127 | 7/0/0 | 18.10892 | 0.00000 |
| 3.13.18 | 131072 | Shared | Blocks | File | 1.51121 | 1.61450 | 1.06835 | 5/0/2 | 0.03750 | 2.62196 |
| 3.13.18 | 131072 | Shared | LeanNative | Native | 36.24975 | 54.99646 | 1.51715 | 7/0/0 | 17.87579 | 0.00000 |
| 3.15.3 | 256 | Unique | Blocks | File | 1.44192 | 1.49737 | 1.03846 | 5/0/2 | 0.06625 | 0.03637 |
| 3.15.3 | 256 | Unique | LeanNative | Native | 35.31046 | 50.78012 | 1.43810 | 7/0/0 | 14.53358 | 0.00000 |
| 3.15.3 | 256 | Shared | Blocks | File | 1.35358 | 1.41304 | 1.04393 | 6/0/1 | 0.13275 | 0.08346 |
| 3.15.3 | 256 | Shared | LeanNative | Native | 33.93046 | 50.44154 | 1.48662 | 7/0/0 | 18.47621 | 0.00000 |
| 3.15.3 | 131072 | Unique | Blocks | File | 1.43008 | 1.65992 | 1.16071 | 7/0/0 | 0.21279 | 0.00000 |
| 3.15.3 | 131072 | Unique | LeanNative | Native | 35.78238 | 52.81075 | 1.47589 | 7/0/0 | 18.66637 | 0.00000 |
| 3.15.3 | 131072 | Shared | Blocks | File | 1.45021 | 1.62717 | 1.12202 | 6/0/1 | 0.16583 | 0.10558 |
| 3.15.3 | 131072 | Shared | LeanNative | Native | 35.62837 | 53.70058 | 1.50724 | 7/0/0 | 18.53588 | 0.00000 |

## All seven methods

Each column is an independent median in ms. Startup is time to the first worker signal and may overlap reading. Read includes the common Unicode import. Inner spans setup, compute and cleanup. Launch includes all those activities. Adding the columns would double count time.

| Python | Rows | Labels | Method | Startup | Read | Setup | Compute | Cleanup | Inner | Launch |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | 256 | Unique | Direct | 37.81754 | 0.54917 | 0.00000 | 0.19937 | 0.00000 | 0.19937 | 38.51458 |
| 3.13.18 | 256 | Unique | Keys | 45.50321 | 0.62554 | 0.00000 | 0.24154 | 0.00000 | 0.24154 | 46.35633 |
| 3.13.18 | 256 | Unique | File | 44.90125 | 0.62713 | 1.57921 | 0.29587 | 0.00000 | 1.87508 | 47.48408 |
| 3.13.18 | 256 | Unique | Zip | 41.61133 | 0.62638 | 7.99983 | 0.26317 | 0.00000 | 8.26300 | 50.43962 |
| 3.13.18 | 256 | Unique | Native | 43.35875 | 0.60046 | 52.41000 | 0.22971 | 0.30196 | 52.97117 | 94.16183 |
| 3.13.18 | 256 | Unique | Blocks | 40.34929 | 0.57646 | 1.36046 | 0.22287 | 0.00000 | 1.59200 | 42.37871 |
| 3.13.18 | 256 | Unique | LeanNative | 40.99887 | 0.56658 | 35.85171 | 0.23446 | 0.12817 | 36.19958 | 78.43500 |
| 3.13.18 | 256 | Shared | Direct | 40.41750 | 0.58954 | 0.00000 | 0.20117 | 0.00000 | 0.20117 | 41.20354 |
| 3.13.18 | 256 | Shared | Keys | 40.94392 | 0.58171 | 0.00000 | 0.08171 | 0.00000 | 0.08171 | 41.58867 |
| 3.13.18 | 256 | Shared | File | 38.62850 | 0.56908 | 1.45962 | 0.10200 | 0.00000 | 1.56529 | 40.69746 |
| 3.13.18 | 256 | Shared | Zip | 41.46817 | 0.60746 | 7.89758 | 0.10437 | 0.00000 | 8.01112 | 50.07187 |
| 3.13.18 | 256 | Shared | Native | 41.41400 | 0.59579 | 53.48004 | 0.07846 | 0.28942 | 53.85546 | 96.21154 |
| 3.13.18 | 256 | Shared | Blocks | 44.42858 | 0.58858 | 1.38292 | 0.08833 | 0.00000 | 1.46600 | 46.45517 |
| 3.13.18 | 256 | Shared | LeanNative | 40.45479 | 0.58858 | 36.59667 | 0.07900 | 0.13042 | 36.81621 | 80.40050 |
| 3.13.18 | 131072 | Unique | Direct | 53.48517 | 17.35258 | 0.00000 | 90.95025 | 0.00000 | 90.95025 | 164.61996 |
| 3.13.18 | 131072 | Unique | Keys | 45.34313 | 17.36463 | 0.00000 | 109.58471 | 0.00000 | 109.58471 | 179.09850 |
| 3.13.18 | 131072 | Unique | File | 44.75392 | 17.10337 | 1.55488 | 115.54608 | 0.00000 | 117.06171 | 179.09742 |
| 3.13.18 | 131072 | Unique | Zip | 50.04892 | 17.60071 | 10.17292 | 116.02471 | 0.00000 | 125.99746 | 192.34438 |
| 3.13.18 | 131072 | Unique | Native | 54.21954 | 17.46975 | 55.57062 | 94.60833 | 0.36008 | 150.53904 | 222.11662 |
| 3.13.18 | 131072 | Unique | Blocks | 52.35838 | 17.16067 | 1.47567 | 94.26971 | 0.00000 | 95.74537 | 165.57992 |
| 3.13.18 | 131072 | Unique | LeanNative | 51.34792 | 17.08633 | 40.28063 | 94.59879 | 0.18229 | 134.49017 | 204.66542 |
| 3.13.18 | 131072 | Shared | Direct | 51.54017 | 19.23292 | 0.00000 | 88.09013 | 0.00000 | 88.09013 | 158.34925 |
| 3.13.18 | 131072 | Shared | Keys | 47.49983 | 17.17725 | 0.00000 | 24.53842 | 0.00000 | 24.53842 | 92.27092 |
| 3.13.18 | 131072 | Shared | File | 51.52046 | 17.53696 | 1.61450 | 30.57238 | 0.00000 | 32.14758 | 101.68375 |
| 3.13.18 | 131072 | Shared | Zip | 50.78775 | 17.39429 | 10.14746 | 30.33992 | 0.00000 | 41.24725 | 110.83813 |
| 3.13.18 | 131072 | Shared | Native | 43.63725 | 17.21967 | 54.67375 | 20.85792 | 0.34296 | 75.42042 | 132.31079 |
| 3.13.18 | 131072 | Shared | Blocks | 48.66663 | 18.23442 | 1.51121 | 25.22879 | 0.00000 | 26.72392 | 93.28804 |
| 3.13.18 | 131072 | Shared | LeanNative | 50.93625 | 17.04125 | 36.10162 | 20.91262 | 0.14813 | 56.40029 | 126.32175 |
| 3.15.3 | 256 | Unique | Direct | 37.66250 | 0.66275 | 0.00000 | 0.22504 | 0.00000 | 0.22504 | 38.49558 |
| 3.15.3 | 256 | Unique | Keys | 35.39371 | 0.64763 | 0.00000 | 0.23688 | 0.00000 | 0.23688 | 36.22446 |
| 3.15.3 | 256 | Unique | File | 41.40925 | 0.66983 | 1.49737 | 0.27000 | 0.00000 | 1.76500 | 43.78567 |
| 3.15.3 | 256 | Unique | Zip | 37.51442 | 0.62504 | 8.14321 | 0.25408 | 0.00000 | 8.39729 | 46.77813 |
| 3.15.3 | 256 | Unique | Native | 35.94396 | 0.62529 | 50.51196 | 0.22229 | 0.29071 | 51.00050 | 89.39246 |
| 3.15.3 | 256 | Unique | Blocks | 40.71579 | 0.66400 | 1.44192 | 0.23675 | 0.00000 | 1.67579 | 43.12121 |
| 3.15.3 | 256 | Unique | LeanNative | 38.70871 | 0.63825 | 35.17271 | 0.24504 | 0.13208 | 35.53921 | 75.01054 |
| 3.15.3 | 256 | Shared | Direct | 36.13175 | 0.67729 | 0.00000 | 0.21129 | 0.00000 | 0.21129 | 36.94600 |
| 3.15.3 | 256 | Shared | Keys | 37.74538 | 0.64417 | 0.00000 | 0.08433 | 0.00000 | 0.08433 | 38.46842 |
| 3.15.3 | 256 | Shared | File | 36.74367 | 0.63304 | 1.41304 | 0.09742 | 0.00000 | 1.51046 | 38.84938 |
| 3.15.3 | 256 | Shared | Zip | 37.13492 | 0.63021 | 7.90925 | 0.10171 | 0.00000 | 8.01204 | 45.60929 |
| 3.15.3 | 256 | Shared | Native | 35.33592 | 0.65079 | 50.12567 | 0.08204 | 0.29600 | 50.52292 | 96.20425 |
| 3.15.3 | 256 | Shared | Blocks | 35.97267 | 0.63167 | 1.35358 | 0.09125 | 0.00000 | 1.44692 | 38.06112 |
| 3.15.3 | 256 | Shared | LeanNative | 37.57967 | 0.64733 | 33.78283 | 0.08550 | 0.12579 | 34.00667 | 72.15417 |
| 3.15.3 | 131072 | Unique | Direct | 45.75962 | 18.10908 | 0.00000 | 93.28192 | 0.00000 | 93.28192 | 158.67442 |
| 3.15.3 | 131072 | Unique | Keys | 44.73683 | 18.02600 | 0.00000 | 113.11471 | 0.00000 | 113.11471 | 178.38696 |
| 3.15.3 | 131072 | Unique | File | 47.45921 | 18.12758 | 1.65992 | 117.27821 | 0.00000 | 118.88979 | 185.62813 |
| 3.15.3 | 131072 | Unique | Zip | 46.45742 | 18.02354 | 8.21112 | 115.44292 | 0.00000 | 123.68913 | 188.12267 |
| 3.15.3 | 131072 | Unique | Native | 46.51600 | 18.36504 | 52.43704 | 98.31117 | 0.38567 | 150.39946 | 216.20133 |
| 3.15.3 | 131072 | Unique | Blocks | 47.92525 | 18.42908 | 1.43008 | 97.20604 | 0.00000 | 98.67671 | 163.64692 |
| 3.15.3 | 131072 | Unique | LeanNative | 43.40208 | 18.15946 | 35.61442 | 96.99138 | 0.16796 | 132.70792 | 193.99054 |
| 3.15.3 | 131072 | Shared | Direct | 46.85442 | 17.71179 | 0.00000 | 89.94892 | 0.00000 | 89.94892 | 154.49958 |
| 3.15.3 | 131072 | Shared | Keys | 48.14504 | 17.92833 | 0.00000 | 25.15800 | 0.00000 | 25.15800 | 91.00325 |
| 3.15.3 | 131072 | Shared | File | 47.43733 | 17.95283 | 1.62717 | 27.33771 | 0.00000 | 28.93183 | 94.65637 |
| 3.15.3 | 131072 | Shared | Zip | 47.18592 | 17.74800 | 8.09512 | 27.67604 | 0.00000 | 35.77117 | 100.20521 |
| 3.15.3 | 131072 | Shared | Native | 47.23350 | 18.06587 | 53.37196 | 22.21342 | 0.35413 | 76.04254 | 140.11837 |
| 3.15.3 | 131072 | Shared | Blocks | 49.12038 | 17.91425 | 1.45021 | 25.51929 | 0.00000 | 26.98712 | 93.64779 |
| 3.15.3 | 131072 | Shared | LeanNative | 48.61750 | 18.01408 | 35.49312 | 22.29121 | 0.15113 | 57.74063 | 125.38967 |

