# Counting overlapping byte matches in merged ranges

For a word of length m, a request [l, r) permits starts in [l, r − m + 1).
Discard empty ranges and merge touching or overlapping start ranges per
word. A final dictionary lookup restores request order and duplicates.

Within a merged range, record up to 128 matches. Binary search counts
sparse hits. If more appear, accumulate counts between sorted request
boundaries from the first unrecorded hit onward. Each slice includes
m − 1 trailing bytes so its last eligible start is tested. Subtracting
two prefix counts answers a request.

Without self-overlap, ordinary byte counting suffices. Otherwise let p
be the smallest possible spacing between matches. Appending the last p
bytes of a match produces the next one. Checking repeated copies together
cannot skip an intervening start because no closer spacing is possible.

Storage is linear in requests. Sorting can outweigh short scans, and
many distinct words can each require a full pass.
