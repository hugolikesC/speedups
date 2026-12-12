# Reuse unchanged records across document edits

On 25 versions of a multilingual document, rebuilding a Unicode category index took **98.308 ms**. Keeping the text and its category records in pieces and applying known edits took **4.572 ms including setup**, a 21.50× speedup. These are measured local times for a real operation on synthetic text.

A simpler algorithm given the same edit offsets took 4.729 ms. It splices the changed records into one flat output. The two approaches were close over the full history because building the first version dominated both. For the 24 updates alone, the piece index ran 1.71× as fast as this splice and 185.90× as fast as rebuilding. The larger ratio applies only after setup and assumes small, localized edits.

## How a byte edit becomes a record edit

The category of each Unicode scalar occupies two output bytes. For example, `Aé9` produces `LuLlNd`. The text takes four UTF-8 bytes and its records take six. Replacing `é` means changing input bytes 1 through 2 and output bytes 2 through 3, counting from zero.

[ScalarIndex](indexed.py) stores cumulative input offsets for pieces of at most 4,096 bytes. Binary search finds the pieces containing each cut. Counting scalars on the shorter side of each cut gives the output offset within that piece. Invalid UTF-8 cuts raise an error. The index retains unchanged slices in order and transforms only the inserted text. Here the original occupied 98,450 bytes and the insertions totaled 422 bytes. Rebuilding processed 2,462,547 input bytes.

The method requires independent, fixed-width records per scalar. Given full snapshots, the index can also match exact old pieces and splice each intervening gap separately. For variable-length output, the [block runner](reuse.py) can recover alignment after insertions using content-defined boundaries. It verifies full byte equality before reuse. Joining block results requires a transform that distributes over the chosen cuts.

## Measurements

Every method returned a complete result for each version. The first five rows receive whole snapshots. The last two receive edit offsets. The direct worker uses the Unicode database and fast byte translation for ASCII. The splice baseline measures the two shortest of the prefix, removed interval and suffix to infer all three output lengths. It keeps a contiguous copy of the revised input. The index keeps pieces instead.

| Method | First version, ms | 24 updates, ms | All 25, ms |
|---|---:|---:|---:|
| Whole document | 3.886 | 94.515 | 98.308 |
| Fixed 2 KiB + alignment | 4.045 | 4.652 | 8.698 |
| Sparse anchors + alignment | 4.484 | 4.162 | 8.645 |
| Single snapshot splice | 4.285 | 1.277 | 5.565 |
| Multi-range snapshot index | 4.094 | 2.623 | 6.717 |
| Known-edit splice | 3.860 | 0.869 | 4.729 |
| Known-edit index | 4.123 | 0.508 | 4.572 |

Each column shows the median of five runs in one process on CPython 3.15.3, macOS arm64. Separate medians may not add exactly. Timing includes cache or index setup and full output assembly. Input generation and byte-for-byte checks against fresh whole-document results happen outside the timer. Machine load affects timings.

## Where the trade-off changes

One splice can span almost the entire input when edits are far apart. Across 12 gallery snapshots with three distant schedule changes per update, the multi-range index took 6.174 ms versus 41.103 ms for single-range splicing. Paragraph caching took 7.943 ms while sending only 10,689 of 1,142,928 bytes to the worker. Peak memory was not measured.

On four unrelated ASCII documents, direct processing won at 0.836 ms versus 2.174 ms for the index. Comparisons and piece management cost time. Many small edits grow the piece arrays, so periodic rebuilding can help. Joining many pieces copies the full output.

Run from this folder with Python 3.10+ and the standard library. See the [usage guide](README.md) for contracts and cache limits.

```sh
python3 -B check.py
python3 -B bench.py --rounds 5
python3 -B bench.py --only gallery --rounds 5
```
