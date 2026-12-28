# Latest archery end standings

A distributed archery league maintains a live board for the most recently
reported end of each entry. An end consists of six arrows worth zero to ten
points each. A new total replaces the old one. Entries with no new report
keep their last score, even if it comes from an earlier end. The board ranks
scores highest first, breaking ties by smaller entry ID.

## Traffic

`cases(seed)` supplies 1,536 synthetic entries across 24 venues and a display
with 24 places. Each entry has a fixed scoring level from five to nine.
Two independent draws from zero through three perturb that level by their
difference for each arrow. The score is capped at ten and a miss scores zero
with probability one in a hundred.

The board opens with one completed end. Over the next five ends it receives
groups of four venues in shuffled order. Each group supplies 256 fresh
totals. For the last three ends, all venues release their totals together.
Each of these batches replaces every score, including scores that happen
to repeat. Two empty requests display the initial board and the board before
the switch to simultaneous releases. This gives 35 requests and 12,288
replacement pairs per job.

## Online implementation

`special(initial, k)` creates an independent board with positional IDs.
`apply(batch)` applies every replacement before returning a tuple of the
leading k IDs. Each batch contains distinct IDs. For example, starting
from scores (52, 58, 52, 55) with k equal to two, replacing entry 2 with
58 and entry 1 with 51 returns (2, 3). Replacing entry 0 with 58 in the
next batch gives (0, 2).

The board keeps one byte per score while all scores are in the range
zero through 60. It searches for each score from 60 down using the native
byte search. Each search resumes just after the previous matching ID,
so ties appear in ascending order. It stops after k hits. An empty request
may reuse the last immutable answer. No future update is needed.

Setup reads and copies n scores. A batch of m replacements costs m writes.
The searches examine at most n bytes per score level visited and use at
most k successful searches and 60 unsuccessful ones. Returning an answer
uses k entries. Sparse updates can still require scanning much of the board.

Scores outside the archery range are also supported across the full signed
input range. The first such score switches the instance to an integer list,
preserving earlier writes, with a stable full sort for fresh answers. This
path uses O(n log n) worst-case ranking work. Both paths use O(n + k)
storage and retain at most one answer internally.

Run `python3 -B check.py` here with Python 3.10 or later. The checks use a
fresh full sort for every request and cover independent boards, full
replacements, boundary scores, ties, empty requests and retained replies.
