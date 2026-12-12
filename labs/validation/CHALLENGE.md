# What if small edits accumulate?

Run `python3 -B challenge.py` from this directory with Python 3.10 or newer. It generates 32 distinct UTF-8 departure boards of 256 flat records each. The task is one validity decision per complete board.

The original [inventory measurements](forward.csv) change a few fields relative to a fixed reference. Earlier edits disappear. Here the cumulative case changes two **new** positions on each update and keeps all earlier edits. After 31 updates, 62 positions have changed. The fixed case repeatedly edits the same two positions. The negative control replaces every entry.

## Compare against the last verified board

Rolling stores 16 groups of 16 entries. Each entry includes its trailing comma or final bracket. An exact byte comparison can skip a whole group. In a changed group, the same test skips individual entries. Each replacement must independently decode as one valid object. A delimiter inside a string can cause a failed probe, which retries the full parser. The opening bracket, 256 complete entries, exact separators and final byte position reconstruct the entire array. Only a complete match commits changes to the reference.

This shortcut targets the closed flat schema in the script. It keeps both group and entry bytes, takes extra space and assumes one reader. The general validator supports many schemas and serializes shared access. A separate optimized control splits candidate entries and memoizes 512 exact bodies. All 318 distinct entries in either sparse workload fit that cache. The cache has an entry limit, with no equal-memory claim.

## One measured run

Five seeded, shuffled rounds on CPython 3.15.3 used process CPU time. Each cell gives median milliseconds for **all 32 boards including construction / the last 24 unseen boards**. Each phase is measured directly. All methods receive fresh byte copies. Generation, copying and I/O are outside the timers.

| Workload | Reused decoder | Adaptive | Entry cache | Rolling |
| --- | ---: | ---: | ---: | ---: |
| Fixed | 14.698 / 10.628 | 1.970 / 0.390 | 2.384 / 1.283 | 0.988 / 0.230 |
| Cumulative | 13.345 / 10.027 | 12.452 / 10.907 | 2.280 / 1.273 | 0.933 / 0.232 |
| Replacement | 13.737 / 10.222 | 15.124 / 11.326 | 21.029 / 15.605 | 20.398 / 15.314 |

Cumulative construction alone took 12, 34, 22 and 19 µs respectively. Rolling was **2.44× faster than the strongest alternative** end to end and 5.49× faster on the continuation. Adaptive needed 26 full parses as changes accumulated beyond its layout budget. Rolling checked 318 entries. Under full replacement it checked all 8,192 and took **1.48× as long** as the reused decoder. Results depend on the data and hardware.

All timed boards are valid. For each workload the script also compares 50 decisions per method with an independent whole-document oracle. These include malformed UTF-8, duplicate decoded keys, irregular layouts, numeric boundaries and a late failure followed by a valid update. It checks that rejected boards leave the rolling reference unchanged.

## How far does reuse extend?

Run `python3 -B challenge.py --sweep` for a separate experiment. At each step a seeded sample picks K distinct positions to replace. A later step can pick those positions again. The table gives median CPU milliseconds including setup and all 32 boards. Each method sees the same bytes and every board is new.

| Changes out of 256 | Decoder | Adaptive | Entry cache | Rolling | Backoff |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2 | 13.940 | 12.502 | 2.351 | 1.012 | 0.999 |
| 16 | 14.271 | 15.877 | 3.531 | 2.565 | 2.521 |
| 64 | 13.944 | 15.271 | 7.007 | 6.321 | 6.440 |
| 96 | 14.703 | 16.093 | 9.619 | 9.285 | 9.234 |
| 128 | 14.359 | 15.619 | 12.076 | 11.371 | 11.627 |
| 160 | 14.106 | 15.879 | 14.071 | 13.602 | 14.970 |
| 192 | 13.867 | 15.367 | 16.160 | 16.118 | 15.246 |
| 256 | 14.052 | 15.735 | 21.823 | 21.033 | 16.134 |
| Dense then sparse | 14.547 | 13.431 | 11.496 | 10.932 | 8.891 |
| Sparse then dense | 14.328 | 12.624 | 12.068 | 11.670 | 8.860 |

Backoff switches to full decoding for six boards after an update changes more than half the entries. It refreshes the reference before estimating change again. The last two workloads switch between 256 and two edits at the midpoint without resetting the validator. Backoff helped both, but also switched too early at 160 edits. At 192 and 256 edits the direct decoder won. Small differences between medians are noisy. The crossover depends on record size, processor and edit distribution.

There is no universal winner. In the original [44-workload table](measurements.csv), Adaptive beat both full-decode baselines in 31 cold cases. Including conventional whole-row memoization among the alternatives leaves 29 cold wins and four warm replay wins. Exact replays and new documents need separate measurements.
