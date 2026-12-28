# Updating vocabulary rankings from complete byte snapshots

An editor might insert a line at the start of a file and change a few words farther down. Much of the text is identical at different offsets. This implementation locates exact shared regions and recounts the gaps between them. It needs only the previous snapshot.

Use `rank = make(vocabulary, k)` from `candidate.py`, then call `rank(document)` on each complete bytes value in order. The vocabulary is a fixed tuple of distinct, nonempty ASCII identifiers. Its positions are the IDs and k ranges from one through the vocabulary size. Each reply is an immutable tuple. Create a new callable for a separate stream.

## Finding text that can be skipped

Equal snapshots reuse the previous tuple. Otherwise the engine compares prefixes and suffixes with `bytes.startswith` and `bytes.endswith` against slices of a memory view. These operations compare contiguous bytes without copying a large candidate substring. The engine takes successful chunks and halves the probe size down to 64 bytes. It can leave matching bytes in a gap.

For a remaining gap of at least 1024 bytes on both sides, the engine selects a 64-byte sample near the middle. It checks offsets relative to each end, then tries `bytes.find` anywhere in the corresponding new gap. If absent it tries a sample near the first quarter. It extends an exact match in both directions and keeps regions of at least 256 bytes. Each side is searched independently to a maximum depth of four, allowing up to 15 interior regions. These regions are ordered and disjoint in both documents. Repeated text can give an inconvenient alignment. Any exact alignment works for counting.

## Why the boundaries matter

Consider replacing `9foo` with `9 foo`. The shared letters alone cannot justify retaining a count for `foo`. At every edge other than a shared document boundary, the engine trims inward until the retained region includes a separator at that edge. It finds separators by translating chunks to a byte alphabet with a single space for every nonword byte. A long uninterrupted run can consume an entire region during trimming.

No token crosses the resulting cuts. The retained regions contribute identical multisets to both documents. For each token, the new count equals its old count plus its count in the new gaps minus its count in the old gaps. Joining gaps with a space prevents accidental concatenation.

For extraction, `bytes.translate` preserves letters, digits and underscore. Every other byte, including each byte above 127, becomes a space. Splitting yields whole maximal runs. A run starting with a digit cannot equal any legal vocabulary entry, so dictionary lookup discards it intact. `Counter` aggregates occurrences before the Python update loop visits distinct runs.

## Maintaining the order

Setup builds a vocabulary dictionary and the all-zero reply. Let B be the smallest power of two at least the vocabulary size. Store a positive count as the negative integer key `ID - count * B`. Ascending keys order larger counts first and break ties by smaller ID. The low bits recover the ID, including when B is one. Python integers allow counts to grow without a fixed width.

The engine updates a sorted list using binary search and insertion for at most 24 changed IDs. For more changes it sorts the current positive keys again. If all changed keys remain strictly after the old kth positive key both before and after adjustment, the old tuple still applies. Otherwise it reads the first k keys and fills any remaining places with absent IDs in ascending order. The first k IDs always contain enough absent IDs when fewer than k scores are positive.

## Costs and limits

For unequal snapshots the engine rebuilds from the new document if either length is below 256 bytes or the old length exceeds twice the new length. After matching, it also rebuilds if the combined old and new gap lengths before joining reach the new document length. These thresholds are heuristics.

Discovery may still read the whole input several times. The bounded recursion keeps byte comparisons and searches linear in combined document length with a constant factor. Dispersed edits, repeated short fragments and long identifiers can leave little reusable text. In that case discovery adds work before a full scan. Translation and splitting allocate temporary bytes and run objects, including nonvocabulary runs. A small ranking change can shift a linear number of list entries. A full sort costs up to O(p log p) for p positive IDs, and emitting a fresh tuple costs O(k).

Between calls the engine retains one document, the vocabulary dictionary, current positive scores and order, and one answer. Setup is linear in vocabulary size plus key hashing and initialization of k places. Releasing the callable releases its references to those structures. The caller can keep any earlier reply independently.

## Checked examples

Run `python3 -B check.py`. An independent regular expression and a full sort check each reply. The script also compares old counts plus added counts with new counts plus removed counts for every extracted identifier, including words outside the vocabulary.

| Stream | Full snapshot bytes | Bytes passed to extraction | Incremental updates | Full rebuilds |
| --- | ---: | ---: | ---: | ---: |
| Shared text | 157702 | 20598 | 8 | 1 |
| Variable edits | 658776 | 106484 | 110 | 2 |
| Token boundaries | 293454 | 52497 | 153 | 9 |
| Embedded long runs | 81842 | 43633 | 7 | 1 |
| Hostile | 1208977 | 1208977 | 0 | 15 |

Each row counts a stream once, including its first snapshot. Equal repeats need neither update nor rebuild. Extraction bytes include both sets of gaps and inserted separators. They exclude discovery, edge translation, ranking and allocation costs. The hostile sequence includes unrelated documents and edits to a 131073-byte identifier. These counts measure extraction volume only and establish no elapsed-time improvement.
