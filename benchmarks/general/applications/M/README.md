# Printer support article suggestions

A support panel offers three troubleshooting articles as soon as an issue
is described. The next three requests refine the list as the printer series,
paper type and test-page outcome become known. Each session has its own
scores. There are only four displays over which to spread any setup work.

The synthetic catalog contains 1,800 articles. Matching the opening topic
adds 50 points to title overlap and quality scores worth up to 14 and 9
points respectively. The first request has no edits. Each later detail
affects only articles tagged for that detail. Generic articles keep their
scores. The input carries replacement scores, so an edit already includes
the effect of earlier answers.

| Detail | Fraction tagged in the model | Match | Mismatch |
| --- | --- | --- | --- |
| Printer series | Two thirds | +18 | −15 |
| Paper type | One half | +8 | −7 |
| Test-page outcome | One half | +12 | −9 |

## Keeping one alternate

`special(initial, k)` copies the scores into a private list. Each `apply(batch)`
returns the leading IDs after all edits, with smaller IDs first on ties.
An empty first request computes the ranking. Later empty requests reuse it.

For a small display, `nlargest` first finds the top scores and one spare.
Searching the score list for each value recovers IDs. For equal values the
search resumes just beyond the preceding match. If `k` exceeds the bit length
of the catalog size, repeated searches could cost too much and the method
uses a stable full sort instead.

The retained articles form an exact leading group. If the last has score
`s` and ID `i`, every unretained article ranks at or below `(s, -i-1)` when
keys are ordered by score and then negative ID. This bound remains valid
for untouched outsiders. A small heap starts with that bound in every slot.
It admits edited outsiders and then the retained articles at their final
scores. Each ID occurs at most once per batch.

If at least `k` keys beat the bound, the heap contains the true leaders.
It keeps an alternate whenever one more key qualifies. If fewer than `k`
qualify, a fresh selection covers any untouched article that might have moved
up. Repeated drops can therefore require repeated full scans. Stored state
consists of the score list, the display size and a tuple of retained IDs.

## Checks

Run `python3 -B check.py` with Python 3.10 or later. The check compares each
reply with stable sorting of the whole catalog. It interleaves independent
sessions, rechecks saved tuples and covers all transitions between 27 ways
to score three articles around a tied group. It also tests both score limits,
complete replacement batches and displays ranging from one ID to the full
catalog.
