# How long does it take to index 500 notes?

The prebuilt Go command `speedindex` met all 16 requirements in the [first session](RESULTS.md) and all 16 again in the [repeat](REPEAT.md). For the 500-note Speedups Galaxy folder, its median wait ranged from 24.911 to 49.640 milliseconds. Lean, the quickest Python command on that task, took 49.170 to 97.206 ms. On a separate set of 150 generated notes, the fastest Python control used a compiled C extension. Go beat it in every matched round.

The [earlier launch study](../vault-launch/RESULTS.md) found that putting the scanner in C did not consistently speed up the whole Python job. Here Go reads the files, scans UTF-8 bytes for heading markers and builds JSON in one pass over the lines. Lean trims imports and quotes titles directly. Reference uses a regular expression. DL jumps between markers. Native calls C once per batch. Comparing complete commands leaves each change’s share of the savings unknown.

## What the caller waited for

Each time is a median over 20 fresh launches. Go appears first in each pair. The CPython version identifies the controls. Both versions faced the same executable with one Go scheduler slot.

| Session | CPython | Folder, Go and Lean (ms) | Paired ratio | Separate, Go and Native (ms) | Paired ratio |
| --- | --- | --- | --- | --- | --- |
| First | 3.13.18 | 38.986 and 91.584 | 2.2426× | 23.975 and 92.033 | 3.5461× |
| First | 3.15.3 | 49.640 and 97.206 | 1.9719× | 31.619 and 101.640 | 3.4816× |
| Repeat | 3.13.18 | 46.574 and 96.989 | 2.0562× | 32.367 and 108.086 | 3.1922× |
| Repeat | 3.15.3 | 24.911 and 49.170 | 2.0095× | 19.335 and 56.245 | 2.7902× |

Dividing Lean’s median by Go’s in the first row gives 91.584 ÷ 38.986, or about 2.35. The [plan](PLAN.md) pairs launches in the same round. Divide the control time by Go’s time in each round, then average the two middle ratios. That gives 2.2426×. Go needed at least 1.20× and 16 wins against each of four controls on both tasks and both builds. Primary paired medians ranged from 1.9719× to 4.9155× initially and from 2.0095× to 3.9023× on repeat.

The clock started just before spawning the process and stopped after it exited and the parent collected the output. That includes startup, imports, file access, scanning, JSON encoding and pipe transport. All 1,600 launches matched the expected bytes. Checking those bytes came afterward. Downloading, building and staging the inputs were separate. One local build took 8.4 seconds and could reuse compiler caches.

Reading the ZIP produced the same 1,906 headings and 103,220 output bytes as Folder. Across both sessions the paired medians against Lean ranged from 1.7171× to 1.9518× on the ZIP and from 3.3552× to 3.9189× on the single starting note. Both checks were secondary.

## One slow launch, four losses

Go’s Folder launches in the repeat’s 3.15 block ranged from 20.613 to 141.281 ms. The slowest came first. Lean took 58.297 ms. All four controls beat the same Go run, which stayed in the results. Go won the other 19 rounds against each. Across all tasks Go won 640 of 640 pairings initially and 636 of 640 on repeat. There were no ties. Each Go launch supplied four comparisons.

Both sessions ran on one Apple Silicon Mac. The original wrapper requested lower priority with `nice(12)`. The [second session](REPEAT-PLAN.md) checked for a nice value of zero and reversed the order, running 3.15 before 3.13. The downloaded executable matched the original byte for byte. Filesystem caches could stay warm between launches. Run order and other activity also limit what we can attribute to scheduling.

The [method](METHOD.md) assumes a trusted, stable local collection of regular UTF-8 files with NFC names. It recognizes a limited Markdown grammar. Its limits include 4 MiB per page and 32 MiB of JSON. The separate collection packed 19,130 headings into ten variations of each of 15 templates. Those variations test specific layouts and tell us little about other repositories.
