# When only a few files change, how much work can a history scan skip?

Imagine a code browser that shows the classes and functions in each Python file at each release. A single file might survive fifteen releases unchanged, even if its name changes. Parsing it fifteen times wastes effort. Git already gives the browser an identifier for the stored bytes, called a blob ID. Two paths with the same ID can share one outline. The browser can also ask which paths changed instead of listing every directory at every release.

## What changed in the measured run

We used 16 consecutive first-parent revisions of this repository, ending at `7dcd5d3`. There were 384 to 413 Python files per revision. Across 6,454 path entries only 423 distinct blobs occurred. Reading every file at every revision requested 49,480,977 bytes from Git. Remembering results by blob ID cut that to 3,192,533 bytes. Reading the first tree and following changes required processing 424 selected entries to rebuild the same 6,454 answers.

Each method ran two independent jobs. One counted bytes, physical lines and tabs. The other parsed the Python source and listed top-level definitions. We never imported or ran the archived files. The table shows median elapsed milliseconds.

| Method | Counts | Python outlines |
|---|---:|---:|
| List each revision and check every path | 915.450 | 7,603.740 |
| List each revision and reuse by blob ID | 295.963 | 758.548 |
| Reuse and ask for each transition separately | 270.809 | 693.496 |
| Reuse and request all transitions together | 102.259 | 547.655 |

**Batched updates were 13.88 times as fast as full recomputation for Python outlines.** Against ordinary blob reuse the remaining advantage was 1.39 times. For counts the corresponding factors were 8.95 and 2.89. This distinction matters. Blob reuse already captures most of the parsing savings. For the cheap check a greater share of the remaining time goes into communicating with Git.

Every plan streamed the requested blobs through one Git process. All but the last used 18 Git processes in total. Grouping all 15 transitions reduced that to four. The third row helps distinguish the benefit of processing fewer directory entries from the benefit of starting fewer processes.

## When it works

A check must depend only on the raw bytes of a file and produce an immutable answer. A project-wide check that follows imports could change when a neighboring file changes. That needs additional tracking. The method trusts Git's identity for each stored blob. It treats a rename as a removal and an addition. A restored file can use its earlier result. We verified the actual bytes at every path and revision, then checked every timed answer against fresh computation.

There is a price for bookkeeping. Across ten generated snapshots of 80 files each, changing just one file per transition led to an 8.89-fold gain for parsing. Changing half gave a 1.82-fold gain. When every file changed, parsing was roughly tied and counting got slower, taking 0.452 ms against 0.305 ms direct. The generated cases start with in-memory file identities, so they exclude the cost of discovering content IDs from scratch.

Output storage still scales with the total number of paths across revisions. The cache keeps one result per distinct blob. Large histories may need to release previous output maps or limit cache size.

## Try it

The [saved run](results.json) used CPython 3.13.18 on a shared arm64 Mac. One warmup per method preceded five rounds in shuffled order. Timings include revision discovery, subprocesses, setup, data transfer, checks and building every result map. The operating system could cache files. Repeated timings reflect this machine and this unusually stable history.

From this directory, run `python3 -B check.py` and `python3 -B bench.py --quick`. Use `python3 -B bench.py --report results.json` for the saved medians. The [README](README.md) explains how to rerun the pinned history with a local Git checkout.