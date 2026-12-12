# Does reading only changes help after batching Git calls?

This follow-up gives both methods the same three Git processes. First, `rev-list` verifies the 16 revision IDs and supplies the corresponding tree IDs. Second, a single `diff-tree --stdin` invocation compares 16 ordered tree pairs, selecting regular `.py` paths. Third, one `cat-file --batch` process streams each distinct blob exactly once.

The `batch_full` plan compares every tree with Git's empty tree. The `batch_delta` plan starts the same way and then compares each tree with its predecessor. Both use the same flags, path filter, raw record parser, ID cache and checks. They differ in the old tree of each pair and in rebuilding result maps from changes. No Git objects are created. The original `memo` and `diff` plans are timed again as references, with 18 and four processes respectively.

## Results

| Window and check | memo ms | diff ms | batch_full ms | batch_delta ms | Full / delta |
|---|---:|---:|---:|---:|---:|
| early lines | 289.108 | 108.619 | 102.200 | 89.396 | 1.143 |
| early structure | 754.562 | 591.986 | 551.945 | 539.988 | 1.022 |
| late lines | 297.056 | 100.555 | 120.979 | 94.228 | 1.284 |
| late structure | 721.642 | 503.275 | 543.295 | 496.014 | 1.095 |

**The gain from skipping unchanged paths shrinks once both methods batch their Git calls.** The last column divides the two three-process medians. On the late window, changes won all five rounds for each check. On the early window, the small 1.022 ratio for outlines included one loss in five rounds. Treat this result as close. Even full listing with batching beat the original four-process diff plan on both early checks. That comparison also changes path filtering and record format.

All plans evaluated 446 distinct blobs in the early window and 423 in the late window. For the three-process comparison, selected path records fell from 3,360 to 446 early and from 6,454 to 424 late. These are reductions in metadata work. Both controls perform exactly the same file checks and return equally complete maps.

The early window runs from `b0b1684` to `436ac67`. Its first snapshot has four Python paths. Later snapshots added 343 paths and changed the contents of 99 existing paths. Those 442 updates account for 13.17% of the 3,356 path appearances after the first snapshot. The late window runs from `aa357e7` to `7dcd5d3`. It starts with 384 Python paths and adds 29, with 11 content edits. That is 0.66% of 6,070 later path appearances. Neither window removed a Python path. Growth explains much of the early turnover.

The [data](results.json) record full pins, work counts, warmup and shuffled run orders, and elapsed nanoseconds. Times are medians of five runs on a shared arm64 Mac using CPython 3.13.18 and Git 2.56.0. Each plan starts with fresh state and includes subprocesses, setup, reading blobs and making every path result. One untimed warmup precedes the measurements. Before timing, all four plans must reproduce the full scan byte for byte at every path. Every timed map is also checked outside the timer.

## Reproduce

Run from the parent lab directory. Replace `../..` with the root of the checkout containing both pinned histories.

```sh
python3 -B strong/control.py --report strong/results.json
python3 -B strong/control.py --history ../.. --check-only
python3 -B strong/control.py --history ../.. --json > local-controls.json
```

The [main lab](../README.md) describes the immutable-result and trusted-object requirements. This additional test needs the pinned SHA-1 empty tree and a Git version supporting raw tree pairs on standard input.
