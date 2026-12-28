# Updating vocabulary rankings across shifted document versions

Call `rank = make(vocabulary, k)` once and pass complete byte strings to
`rank` in order. The vocabulary is a tuple of distinct ASCII identifiers.
Their positions give the permanent IDs. Each reply is a fresh or reused
immutable tuple of the first k IDs in descending frequency order, with
lower IDs winning ties.

## Find a region that can be recounted independently

Keep the previous snapshot. An identical snapshot can reuse its reply.
For different sizes, first check for a whole snapshot at the beginning
or end of the longer one. Otherwise test a quarter of the shorter length
at either edge. If neither test succeeds, count the new document in full.

Where an edge matches, binary search narrows the remaining uncertainty
at each end to at most 24 bytes. The comparisons use exact byte operations
on contiguous views. Each test starts beyond the already verified part.
The suffix is measured from each document's own end, so an insertion
can move every following byte without losing the match. The two shared
regions never overlap. Stopping the search early puts uncertain bytes
inside the region to recount.

A shared byte sequence can still have different token boundaries.
Appending `3` to `foo` removes one `foo` and creates one `foo3`.
Prepending `9` instead makes the entire run ineligible. If a run crosses
the left cut in either version, move the cut back through all adjacent
word bytes in the common prefix. The backward search uses reversed
chunks up to 65,536 bytes each. Likewise, consume any crossing run in
the common suffix by advancing both right cuts the same distance.

Neither cut now splits a run in either version. The excluded prefix
and suffix therefore contribute identical counts. Subtract the runs in
the old middle and add the runs in the new middle. A bytes regular
expression extracts maximal ASCII letter, digit and underscore runs.
Dictionary lookup rejects every digit-led run as a whole because no
valid vocabulary entry begins with a digit. All other bytes separate
runs, including zero and bytes above 127.

## Maintain the ranking

Let S be the smallest power of two at least the vocabulary size. The
sorted list holds the negative keys `ID - S * count` for positive counts.
A one-count difference outweighs any ID difference. The low bits recover
the original ID. All arithmetic uses Python integers.

Small changes use binary search and sorted list updates. A changed key
that stays between its neighbors can be replaced in place. If no update
moves an ID into, out of or within the first k positions, the previous
reply remains valid. Larger batches sort the positive keys again. If
there are fewer than k positive IDs, the missing entries are filled by
unused IDs in ascending order. The first k IDs always contain enough
zeros for this step.

## Costs and limits

Construction indexes the vocabulary. Between calls the evaluator retains
one snapshot, its positive scores and sorted keys, the vocabulary index
and one answer. All are local to the stream. Releasing the evaluator
releases its references. Counting temporarily materializes lists of runs
and frequency tables. The algorithm can still compare a linear number
of bytes per call. A single long run can require scanning back to the
beginning. A list insertion can shift every positive key, and materializing
a changed answer costs at least k output entries.

A shorter length below 96 bytes, a length ratio above two or a combined
recount region over three quarters of the new length selects a full
count. These are heuristics. Far-apart changes can hide a large shared
interior. Short documents may pay more for finding boundaries than they
save on counting.

## Reproducible checks

Run `python3 -B check.py`. An independent byte loop counts complete
documents and sorts all IDs. Checks include saved answers, interleaved
engines, extreme k, arbitrary bytes, ties, shifts and 140,000-byte runs.
A separate diagnostic replays the boundary selection and checks both
cuts. The quantities below count bytes supplied to run extraction per
stream, including the initial snapshot and both sides of each recount.

| Example | Versions | Selected bytes | Full extraction bytes |
| --- | --- | --- | --- |
| Local changes | 101 | 13,689 | 588,690 |
| Ties | 36 | 1,813 | 19,860 |
| Long runs | 7 | 2,520,005 | 3,920,003 |
| Edits at both ends | 16 | 72,136 | 72,136 |

These counts omit discovery, boundary repair, allocation, ranking and
release. They give no runtime comparison.
