# Reuse Unicode records when a document changes

A multilingual editing session produced 25 complete Unicode category indexes. Rebuilding from scratch took **98.308 ms**. Given each edit’s byte offsets, a piece index took **4.572 ms including setup**, a **21.50× speedup**. The text is synthetic. Both timings cover classification and full output assembly.

A flat splice with the same edit offsets took 4.729 ms. Most of the time in both methods went into building the first version. Over the next 24 edits alone, the piece index was 1.71× as fast as the flat splice and about 186× as fast as rebuilding. That last comparison excludes setup and depends on how little text changed.

## Mapping a text edit to its records

Each Unicode scalar contributes two ASCII bytes. The three scalars in `Aé9` occupy four UTF-8 bytes and produce six output bytes, `LuLlNd`. Replacing `é` changes input bytes 1 and 2 and output bytes 2 and 3, counting from zero.

[ScalarIndex](indexed.py) stores text and records in matching pieces of at most 4,096 input bytes. A binary search on cumulative byte offsets locates each cut. Counting scalars on the shorter side of a cut finds its output offset within the piece. A cut inside a scalar is invalid. The index retains unchanged slices in order and classifies only the insertion. Here the worker saw 98,450 bytes initially and 422 more across all edits. Rebuilding processed 2,462,547 bytes.

This works when each scalar produces a fixed number of bytes independently of its neighbors. Given complete snapshots, the index can match old pieces and splice each gap separately. For variable output lengths, the [block runner](reuse.py) uses exact byte equality to reuse previous results. Joining them is valid only when transforming the pieces separately gives the same result as transforming their concatenation.

## What the timings include

Every method returns a complete category index for every version. The first five rows receive whole snapshots. The last two receive edits. Direct classification uses the Unicode database and a fast byte translation for ASCII. The flat splice measures the two shortest spans among the prefix, deleted text and suffix, then infers the third length from the old output. It also builds a contiguous revised input. The piece index leaves that input in pieces.

| Method | First version, ms | 24 updates, ms | All 25, ms |
|---|---:|---:|---:|
| Whole document | 3.886 | 94.515 | 98.308 |
| Fixed 2 KiB + alignment | 4.045 | 4.652 | 8.698 |
| Sparse anchors + alignment | 4.484 | 4.162 | 8.645 |
| Single snapshot splice | 4.285 | 1.277 | 5.565 |
| Multi-range snapshot index | 4.094 | 2.623 | 6.717 |
| Known-edit splice | 3.860 | 0.869 | 4.729 |
| Known-edit index | 4.123 | 0.508 | 4.572 |

Each column is the median of five runs in one process on CPython 3.15, macOS arm64. Separate medians need not add exactly. Timings include setup and result assembly. Generating inputs, flattening the indexed source for verification and comparing every output byte against a fresh result took place outside the timer. Peak memory was not measured.

## Where the choice changes

A single splice can span nearly a whole document when edits are far apart. Across 12 gallery snapshots with three distant schedule changes per update, the multi-range index took 6.174 ms and a single splice took 41.103 ms. Paragraph caching took 7.943 ms while sending only 10,689 of 1,142,928 input bytes to the worker.

Direct classification won on four unrelated ASCII documents, taking 0.836 ms against 2.174 ms for the index. Small edits can also leave many pieces to manage. Joining them still copies the output. See the [independent comparison](CHALLENGE.md) for the effect of switching between two typing locations.

Run from this folder with Python 3.10+ and the standard library. The [usage guide](README.md) describes the cache and its limits.

```sh
python3 -B check.py
python3 -B bench.py --rounds 5
python3 -B bench.py --only gallery --rounds 5
```