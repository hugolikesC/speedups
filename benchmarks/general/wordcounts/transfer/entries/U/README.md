# Ranking words by cancelling unchanged byte ranges

Call `rank = make(vocabulary, k)` once for a fixed tuple of distinct byte
identifiers and then call `rank(document)` on each complete bytes snapshot.
IDs start at zero in vocabulary order. Each reply is a fresh or reused
immutable tuple. No edit log, position hints or prior stream are needed.

## Discovery and exact cancellation

A moved section can be ignored if its complete tokens appear once in each
version. For example, moving two paragraphs past each other changes their
positions while preserving the counts inside them. The engine keeps the
last snapshot and looks for equal ranges in the next one.

1. Compare the two ends in blocks down to 32 bytes. Slice comparisons
   establish an equal prefix and a disjoint equal suffix.
2. In a remaining gap at least 512 bytes long, search for a 192-byte sample
   from the new gap anywhere in the available old ranges. Try the center
   first, then near each end in case the center crosses a splice. Extend
   a match in both directions with exact byte comparisons.
3. Keep only the part starting and ending with a separator, except at
   shared document boundaries. Look at most 96 bytes inward at each cut.
   If a separator is unavailable, decline that range. Split the unmatched
   ranges on both sides so neither occurrence can be used twice. Search
   large gaps first and stop after 16 samples.
4. Count runs in the remaining new ranges and subtract runs in the
   remaining old ranges. Use one full scan on first use, on small or
   very different lengths, or if the gaps together exceed four fifths
   of the new size. An exactly equal snapshot returns the saved reply.

Every cut has a separator on the cancelled side. A maximal word run
therefore cannot straddle a cut, even when an edit inserts or removes
a separator. Unmatched ranges are scanned separately. Equal disjoint
ranges cancel with their full multiplicity in any order. A missed match
only leaves extra work. The byte pattern collects whole ASCII letter,
digit and underscore runs. The vocabulary excludes digit-led keys, so
a run like `9foo` never contributes a `foo` suffix. Other bytes, including
all non-ASCII bytes, are separators.

## Maintaining the first k

For vocabulary size V, store each positive count as the integer
`ID - V * count`. Smaller codes rank first and the remainder modulo V
recovers the ID. Counts use Python integers. Retain zero scores for
IDs below k. A zero with a larger ID already has at least k predecessors.

After a full sort keep the first k codes and up to 32 more. During a
sparse update the previous last retained code is a fixed threshold.
Remove and insert all changed codes on the retained side by binary
search. The resulting sorted list still contains every score at or
below that threshold. If it contains at least k entries its first k
are exact. Otherwise sort the live scores again. Also rebuild when
more than 32 changes touch the retained side to bound list shifts.

## Costs and limits

Setup indexes the vocabulary and the first k zero scores. Retained
state includes those maps, current scores, one snapshot, a bounded
ranking prefix and one reply. Releasing the wrapper drops its references.
Temporary byte slices, run lists and counters can take linear space in
the input size. Matching still reads bytes and can copy large slices.
The fixed search budget limits repeated passes and fragmentation.
A repeated sample may match an unhelpful occurrence. Short records,
long unbroken words and dense changes can force full scans after
discovery work. A rebuild sorts up to V integers. Large k also makes
list shifts and output construction expensive.

## Checks

Run `python3 -B check.py`. An independent byte loop and complete sort
check every reply, exact types, ties and saved answers across interleaved
wrappers. The test also compares the two cancelled multisets for all
runs, including non-vocabulary words. It covers empty snapshots,
arbitrary bytes, duplicate blocks, long identifiers, new digit prefixes,
edits at block boundaries, changes beyond the search budget and depletion
of the extra ranking entries.

The deterministic examples count bytes passed to run extraction per
stream, including old gaps and initial full scans. The direct column
counts every complete snapshot once.

| Example | Snapshots | Full scans | Gap updates | Equal repeats | Extraction bytes | Direct bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Local edits | 95 | 4 | 90 | 1 | 23,340 | 472,013 |
| Moved sections | 6 | 1 | 5 | 0 | 19,423 | 70,580 |
| Dense rewrites | 9 | 9 | 0 | 0 | 58,601 | 58,601 |

These counts exclude discovery, allocation, ranking, setup and release.
They do not establish an elapsed-time gain.
