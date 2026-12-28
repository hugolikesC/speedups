# When reusing a file summary pays for finding the edits

A file watcher receives consecutive versions as complete byte strings. The writer supplies no log of insertions or removals. Comparing the new bytes to the last version costs time. On the [four new applications](RESULTS.md), the package beat reading everything again on six of eight streams on both Python builds. A rival editor still won half the comparisons. The difference matters when choosing an algorithm for a particular service.

## Turning a complete version into a reusable answer

The caller supplies an operation on one byte string and a way to combine results in order. Combining the summaries of any two neighboring pieces must give the same answer as summarizing their concatenation. This is a property of the application. For example, a longest run of dry days can straddle a split between two pieces. The length of the longest run on each side alone is insufficient. A valid summary also keeps enough information to join a trailing run to a leading one.

The reducer can reuse summaries when bytes move. It also has a path for low similarity. A probe can help choose where to spend search effort. Matching a few sampled bytes never proves that two pieces contribute the same answer. The engine must establish an exact match before reusing the old work. The [API](../../../docs/revisions.md) specifies the required callback behavior.

## The cost of discovery

The fresh panel contains four independently written applications with two seeds each. Every method starts fresh, handles all snapshots in order and releases its engine while keeping returned answers available. Each stream has eight balanced measurements after warmup. The following geometric means divide each competing median by the package median, giving every stream equal weight. The two runtimes are CPython 3.13 and 3.15 on one Apple silicon machine.

Across 434 snapshots the full scan submitted 12,132,358 bytes to application code. SnapshotReducer submitted 7,018,869, in 1,192 calls with 2,061 merges. The earlier editor V submitted just 6,234,588 bytes but made 6,088 calls and 7,142 merges. These counts exclude the matching itself. Elapsed times include it.

The package achieved 1.92× and 1.88× over full scanning. The ratio of summed medians was larger at 2.69× and 2.32×. An expensive pen trace whose middle shifted drove much of the saving. The geometric means against a cache of blocks at fixed positions were 1.59× and 1.57×. Against V they dropped to 1.02× and 1.06×. The package beat each of those two competitors on four streams per runtime.

## The losses tell different stories

In the pen trace, the 3.13 package beat full scans by over six times on both seeds. V still completed each stream sooner. The dry spell ledger favored V as well. In the loom audit, samples stayed similar while other bytes changed. Scanning the full document won on both seeds and both interpreters. The package recovered some of the cost of a more aggressive search. The first reply also deserves separate attention. It arrived sooner than a fresh full scan on only two of eight streams on 3.13 and one on 3.15.

On 22 familiar streams, the package beat full scans 20 times per interpreter. It beat V six times on each. V had been chosen for these kinds of inputs and the earlier results informed the package design. Keeping the panels separate prevents a useful improvement on new failure cases from concealing regressions on older ones.

The two seeds for each problem share the same generator. Eight streams do not represent eight separate applications. The [source history](../../general/histories/RESULTS.md) adds a small example with actual consecutive versions of a Python file.

Use the [replay guide](README.md) to reproduce the complete comparison. A file watcher should measure the actual mix of saves, repeated files, shifts and replacements. If the writer already supplies edit offsets, there is a different opportunity to avoid discovery entirely.
