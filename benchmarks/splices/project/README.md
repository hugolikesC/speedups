# Editing a source file and a report index

This replay uses the first-parent history ending at `b2786e1474ee11a559cd449b5780667b6fa75023`. Each stream starts at its file's first appearance and includes every subsequent change in content through that commit, in order. No revisions were synthesized to increase the workload. Both histories are shorter in total bytes than the synthetic experiments.

| Stream | File | Revisions | Initial bytes | Final bytes | Inserted bytes | Removed bytes | Full snapshot bytes |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `source-layout` | `tools/verify.py` | 58 | 3,524 | 18,355 | 59,107 | 44,276 | 555,097 |
| `report-words` | `reports/README.md` | 64 | 909 | 12,246 | 37,631 | 26,294 | 486,512 |

Full snapshot bytes sum the original length and every updated length. Inserted and removed bytes count the changes after the initial snapshot. The first stream has 42 pure insertions and 15 replacements. The second has 50 pure insertions and 13 replacements. Neither history contains a pure deletion under this edit rule. These are input volumes. An implementation may inspect, move or allocate a different number of bytes.

## What constitutes a change

The input supplies one contiguous replacement per pair of successive snapshots. Offsets are half-open byte positions in the current document. The extractor takes the longest equal prefix and then the longest equal suffix that fits without overlap. For any candidate with a shorter prefix and a longer suffix, increasing its prefix by one can cost at most one suffix byte. Taking the longest prefix therefore maximizes the possible total number of retained bytes, with ties decided in favor of the prefix. This minimizes both removed and inserted lengths among single replacements.

A character change may start in the middle of a line. A single replacement spanning multiple distant changes can also include unchanged lines. A line-range diff would give different offsets and possibly several edits. The study assumes edit positions and replacement bytes are already provided. Computing them from complete snapshots, reading Git objects and preparing the inputs are separate work.

## Metrics

`project.cases()` maps each stream name to `(initial, scan, merge, edits)`. Both scans return a seven-integer tuple in this order.

1. Total bytes.
2. Bytes other than separators.
3. Number of nonempty runs between separators.
4. Number of runs longer than the limit.
5. Total extra cuts required to split each such run into bounded chunks.
6. Leading run length, zero if the document starts with a separator.
7. Trailing run length, zero if it ends with a separator.

For `source-layout`, LF separates lines and the limit is 96 bytes. A byte-oriented viewer that keeps a final empty row needs `total - payload + 1 + cuts` rows. For `report-words`, the six ASCII whitespace bytes separate tokens. A 48-byte cell needs an emergency break for each extra chunk of an overlong token. This counts individual token breaks, independent of surrounding text. These metrics model byte budgets. They omit glyph widths, tab expansion, syntax interpretation and proportional layout.

Merging can join just one pair of runs. If both inner edges are nonempty, combine their lengths and replace the old two contributions with the joined contribution. A nonempty run of length `n` contributes `(n - 1) // limit` extra cuts. Extend an outer edge only if its entire side contains no separator. This computes the same tuple as scanning the concatenation, including on empty pieces. Associativity follows from concatenation.

## Specialist and limits

`project.special(name, initial, scan, merge)` uses the named metric directly. It keeps a bytearray with one class byte per original byte, separating breaks from payload. Replacing bytes by others in the same classes leaves all current and future answers unchanged for those positions. For a small splice, it searches for the nearest untouched separators and counts whole affected runs by adding the two unchanged edge lengths to the removed and inserted pieces. Subtracting the former counts and adding the latter updates the totals. The outer widths change only when the affected region reaches the corresponding document edge.

If at least half the old document is removed, the implementation rebuilds from the retained sides and the insertion. In the local path the cost also includes both boundary searches and shifting a contiguous suffix when lengths change. Either can be linear in document size. Stored state scales with the current length. This specialist depends on the known meaning of separators and cannot evaluate an arbitrary callback.

## Reproduce

Run from this directory with Python 3.10 or later. Offline replay requires only the standard library and the fixture.

```sh
python3 -I -B -S -bb check.py
```

The checker verifies every complete snapshot's SHA-256, compares answers with independent run counts, checks small exhaustive trimming examples, tries arbitrary byte splits and interleaves splices on independent documents. It also exercises deletions, retained answers and repeated reads. `project.diagnostics(initial, edits)` provides the snapshot accounting above.

The fixture `history.jsonl` begins with a format tag and the anchor commit. Each record stores the file, original commit ID, SHA-256 of the full revision and either the initial text or the start, stop and inserted text. Every stored fragment in these histories is valid UTF-8. Byte positions are preserved by encoding the JSON strings back to UTF-8. Source text is handled only as data.

For an optional independent rebuild, supply a trusted local repository containing the complete pinned ancestry and objects.

```sh
python3 -I -B -S -bb extract.py PATH_TO_REPOSITORY
```

This compares the reconstructed fixture byte for byte. Add `--out NEW.jsonl` to write a new file instead. The extractor reads first-parent commit IDs and the two named objects at each revision, skips unchanged objects and rejects an incomplete history. It uses local read-only Git commands with lazy fetching and transport disabled.
