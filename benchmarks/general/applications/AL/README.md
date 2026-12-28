# Live volleyball attack statistics

A match dashboard polls the complete play-by-play feed more often than
rallies finish. Each reply supplies attack counts for both teams. The
dashboard can compute each team's total attempts by adding its three
counts, and its attack efficiency by dividing kills minus errors by
attempts when that total is positive.

## Feed and reply

| Side | Kill | Error | Rally continued |
|---|---|---|---|
| Home | `[HK]` | `[HE]` | `[HC]` |
| Away | `[AK]` | `[AE]` | `[AC]` |

Every literal four-byte tag counts wherever it occurs. Other bytes have
no meaning. An incomplete tag contributes nothing until it is complete.
The reply is a tuple containing all six counts in table order, the first
three bytes and the last three bytes. Shorter inputs use all their bytes
for both boundaries. Empty input gives six zero counts and two empty
boundaries.

Each tag contains only one opening bracket, so two occurrences cannot
overlap. To merge adjacent summaries, add the counts and scan the left
tail joined to the right head. Neither side alone is long enough for a
tag, and every tag crossing the split fits in these six bytes. Thus
merging gives the same answer as scanning the concatenation, regardless
of grouping. For example, joining `b"[HK][A"` and `b"E][HC]"` yields
counts `(1, 0, 1, 0, 1, 0)`.

## Polls and manual implementation

The synthetic feed starts after 100 to 120 rallies. Each rally has up to
five attacks with a zone and an outcome. Eight more rallies arrive with
several unchanged polls between updates. One poll sees an unfinished
tag and one revision corrects a terminal outcome without changing length.
Each snapshot is a fresh bytes value. The feed models attack records
only and does not enforce set scores.

`special()` retains the last snapshot and reply. Its `apply(data)`
checks byte equality first. For a verified append it counts tags starting
in the old three-byte tail or later. Any other change causes a full scan.
An equality or prefix check may still read the entire old feed. A full
scan makes six byte searches, while a merge examines only bounded data.
Truncations and frequent corrections can remove most opportunities for reuse.

Run `python3 -B check.py` on CPython 3.10 or later for both seeds, binary
inputs, split tags, merge grouping, interleaved instances and saved replies.
