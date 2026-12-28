# Exact top k with a sorted reserve

`make((initial, k))` creates an independent ranking. The indices of the tuple
`initial` are the IDs. Scores are integers in [−10¹², 10¹²], with
`1 <= k <= N = len(initial) <= 2**31`. Each `apply` takes a tuple of
`(id, new_score)` pairs with distinct IDs, commits all replacements and returns
a tuple of the first k IDs by descending score, then ascending ID.

```python
from engine import make

rank = make(((4, 9, 9, 2), 2))
first = rank.apply(())
assert rank.apply(((0, 9), (1, -2))) == (0, 2)
assert first == (1, 2)
```

The engine stores every score and keeps aligned lists of sorted
`(-score, id)` keys and their IDs. A rebuild retains the best
`M = min(N, max(64, 2*k))` entries. The last retained key becomes a fixed
inclusive cutoff. For M = N the cutoff admits every legal key.

Each batch compares old and new keys against that same cutoff, even when its
original owner moves. At most 16 total deletions and insertions use binary
search and list shifts. Larger batches filter stale keys by current score, sort entrants
and sort the two concatenated runs. Unique request IDs ensure that only stale
keys fail the score check. Growth past 2M entries trims the lists to M and
tightens the cutoff. All omitted keys rank behind every retained key, so the
first k are exact whenever at least k entries remain.

The engine rebuilds if the updated list would hold fewer than k entries or
if the batch requires at least N list edits. For N ≥ 16M, a rebuild first
ranks every d-th ID, where d is the
largest power of two at most √(N/M). The Mth sampled key gives a safe bound
because M sampled IDs already qualify. A full scan retains every ID through
that key. Otherwise all IDs enter the sort. Stable descending score order on
increasing IDs resolves ties.

Let b count requested replacements, e count list edits and a count insertions.
With no edits the cost is O(1 + b). Without a rebuild, the small edit path
costs O(b + eM + k) including list shifts. The bulk path costs
O(b + M + a log(a + 1)) on CPython,
using a linear merge of two ordered runs. Construction and rebuilds cost
O(N log(N + 1)) in the worst case. A biased sample can admit all IDs, and
even a single demotion can exhaust a depleted reserve. Space is O(N),
including temporary lists. The engine caches only the most recent reply.

Run `python3 -B check.py` from this directory with CPython 3.10 or newer.
The checks compare replies against a full sort, including exhaustive
three-ID transitions, biased samples, interleaved engines and retained
answers after engine deletion.
