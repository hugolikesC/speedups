# Can a file check stay fast after Python exits?

Imagine a local code browser that lists all top-level functions and classes in each revision. It gets one new commit, produces a complete list and exits. Tomorrow it starts from scratch. A previously [measured shortcut](../labs/history/SUMMARY.md) let the browser see the entire history at once. How much of the benefit survives when it has to answer before the next commit arrives?

We [fixed a new test](../labs/history/restart/PLAN.md) on 16 later revisions of this repository. The first contained 775 Python files. Subsequent commits added 92 and changed the contents of nine existing paths. Across all revisions there were 13,254 path appearances and 876 distinct file contents. No Python path disappeared. This is a favorable workload for reuse.

## What crosses the process boundary?

Git already labels each file’s contents with a blob ID. Given a trusted repository, the same ID means the same bytes. The [worker](../labs/history/restart/snapshot.py) asks Git for all the path names and IDs in the new tree. A fresh worker parses each distinct file once within the revision. A returning worker looks up the saved answers and asks Git for the missing bytes. Both workers return a complete JSON list in the same path order.

The returning worker saves just the latest snapshot. A file can move or have a second name without needing another parse. Remove its last copy from one revision and bring it back in the next, and the program must check it again. The [store](../labs/history/restart/store/README.md) writes a replacement file before discarding the old one. It includes a checksum to catch accidental damage. The caller provides a trusted local directory and a single writer.

## Count the initial cache fill

For outlines, the first run actually cost more with saving enabled. The median rose from 811 ms to 823 ms. On the second revision the worker needed just seven new parses. That request fell from 816 ms to 132 ms. Over all 16 commits, the total fell from 13.585 seconds to 2.687 seconds. **Keeping one generation was 5.06× as fast as starting fresh.** It won all six measured rounds.

Both methods started Python 16 times and Git 32 times. Reuse cut the source bytes delivered by Git from 88.14 MB to 5.75 MB. The 16 saved files totaled 3.26 MB. A cheaper check that counted bytes, lines and tabs had the same input savings, yet its time fell only from 2.924 seconds to 1.793 seconds, a 1.63× gain.

## When can we do better?

If all commits were already available, one worker could ask Git for the changes in a batch. Outlines then took 0.959 seconds, 2.80× faster than the returning worker and 14.17× faster than fresh scans. Both reuse methods parsed exactly 876 files. The batch started Git three times and kept the answers in memory.

The [measurements](../labs/history/restart/RESULTS.md) include starting Python, launching Git, reading and writing the local cache, serializing every answer and waiting for the worker to exit. Each method occupied every position in the order twice. The reported times are medians of six complete runs on an arm64 Mac with CPython 3.13.18. One warmup was excluded. The operating system could keep file data in memory. Uploading a cache to another machine or waiting for a hosted worker would add costs.

Every result was [checked](../labs/history/restart/oracle/README.md) against recomputing every path. That comparison covers the complete bytes, including syntax diagnostics and filenames. The input counts alone could miss an outdated result. A different parser or a change to the checker must invalidate the previous answers. A tool that follows imports also needs to track the imported files. Reuse by blob ID alone would be incorrect.

[Try the commands](../labs/history/restart/README.md) on a pair of your own commits. Compare both runs with fresh checks. Include the initial fill, check the size of the stored results and choose how long you expect those results to remain useful.
