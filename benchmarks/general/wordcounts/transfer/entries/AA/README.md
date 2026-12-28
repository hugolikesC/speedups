# Ranking identifiers across complete byte snapshots

Create a callable with `rank = make(vocabulary, k)` and call `rank(document)` for each version in order. Each input is a complete immutable byte string. Vocabulary entries are distinct ASCII identifiers in permanent ID order, and `k` ranges from one through the vocabulary size. The result is a tuple of IDs ordered by decreasing frequency and then increasing ID, including zero counts when needed.

For example, give `foo`, `bar` and `foobar` IDs 0, 1 and 2. With two requested IDs, the document `foo bar bar` returns `(1, 0)`. Removing the first space produces `foobar bar` and returns `(1, 2)`. The edit must remove two old token occurrences and add one new occurrence even though only a separator changed.

## Discovering which bytes need counting

The first document is counted in full. An equal snapshot reuses the last tuple. For other versions the engine looks for regions that can be omitted from both inventories.

* Compare raw prefix extensions and then suffix extensions, bounding their combined length by the shorter document. Suffixes are aligned at their respective ends, so insertion or deletion near the front can preserve the whole tail. The comparisons stop at a coarse resolution. Leaving some matching bytes to count is safe.
* Move the prefix boundary back to just after a separator. Move the suffix boundary forward to a separator. A search looks at most 256 bytes into each matching end. If it finds no separator, abandon that end. This also handles edits deep inside an arbitrarily long identifier.
* If both remaining fragments together would cost at least half the new file in bytes, try one interior match on sufficiently large files. This handles sliding windows where rows leave at the front and arrive at the back. Leave a margin of roughly one thirty-second at each end of the new file. Search for the first 64 bytes of the interior in the old file and verify the entire proposed span byte for byte. Within that match, remove the same stretch between two separators in both documents. Retaining both separators prevents a new token at the join.
* Count the new file in full when no useful match is proved. Files shorter than 512 bytes on either side and large length changes go directly to this path. The interior search requires at least 4096 new bytes.

Every omitted region contributes the same whole runs in both versions. Therefore the multiset difference of the remaining fragments equals the difference of the full inventories. Repeated anchors can defeat discovery, but a partial match never establishes equality.

## Translation and ranking

A fixed 256-byte table preserves ASCII letters, digits and underscore. It maps every other byte to a space. Translation followed by whitespace splitting produces maximal runs, so `9foo` stays intact and cannot match any legal vocabulary entry. Case is preserved. A `Counter` counts the runs. For an edit the engine subtracts the old fragment counts from the new ones and applies the signed changes to the vocabulary scores.

With vocabulary size `V`, encode count `c` for ID `i` as the integer `i - c * V`. A difference of one occurrence outweighs any difference between IDs. Sorting these keys in ascending order gives the required tie rule, and the remainder modulo `V` recovers the ID. Python integers accommodate wide counts. Only positive counts need entries in the score table. Zero counts have their ID as their key.

A sorted list retains the first `k` keys and up to 16 reserves. It contains exactly the keys at or below a stored cutoff. Each update removes and inserts keys against the same cutoff until the batch ends. All outsiders still rank after the list. Excess reserves can be trimmed by lowering the cutoff. If fewer than `k` entries remain, or more than 16 IDs touch the list, rebuild from the score table. A rebuild selects the smallest active keys and fills any remaining positions with the lowest unused IDs. If no changed key was or becomes as good as the previous kth key, all previous winners keep their order. New tuples never modify saved replies.

## Checked examples

Run `check.py` without arguments. An independent byte scanner and full sort check every reply and its types. Tests include all 256 possible intervening bytes, digit prefixes, long runs, changes at both ends, random edits, interleaved engines, saved tuples, extreme values of `k`, reserve exhaustion and a misleading interior anchor. The example streams also check conservation of every valid token, including tokens outside the vocabulary.

| Stream | Snapshots | Equal repeats | Fragment updates | Full extraction bytes after skipping repeats | Bytes sent to the counter input routine |
| --- | --- | --- | --- | --- | --- |
| Insertions, deletions and replacements | 61 | 2 | 58 | 661849 | 23900 |
| Sliding windows | 12 | 0 | 11 | 93547 | 17876 |
| Complete rewrites | 20 | 0 | 0 | 107945 | 107945 |

The final column includes the first document, every full fallback and both fragments of each update. These counts describe tokenizer input only. They omit discovery comparisons, separator searches, fragment copies, dictionary work, ranking and release. They give no elapsed time comparison with regular expression extraction and counting.

## Costs and limits

Each engine builds its own vocabulary index. It retains one document, the index, a sparse score table, the sorted leading keys and one answer. Translation, splitting and counting temporarily allocate storage proportional to the fragments or the full file. Releasing the engine drops its references. Calls in separate streams share only fixed constants and code.

Discovery can still examine a linear number of bytes. The potential saving is avoiding most token creation and counting when exact matches survive. Scattered edits, repeated patterns, very long runs or large shifts can incur discovery costs and full extraction together. For small documents the extra translation pass can dominate. Each sorted list edit can move a number of elements proportional to `k`. Large batches or frequent displacement of winners can force repeated selection or sorting of all active scores, and producing a fresh tuple takes work proportional to `k`.
