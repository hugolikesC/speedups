# Exact top k with cached block rankings

`make((initial, k))` takes a tuple of `N` integer scores in
`[-10**12, 10**12]`, with `1 <= k <= N <= 2**31`. An ID is a zero-based
index. Each `apply` takes a tuple of `(id, new_score)` pairs with distinct
IDs. It commits all replacements and returns the first `k` IDs by descending
score, breaking ties by smaller ID. An empty batch reads the current ranking.

```python
from engine import make

ranking = make(((7, 7, -2, 0), 2))
before = ranking.apply(())                  # (0, 1)
assert ranking.apply(((0, -3), (2, 7))) == (1, 2)
assert ranking.apply(((3, 7),)) == (1, 2)
assert before == (0, 1)
```

## How it works

Split contiguous IDs into blocks of width `B`, the largest power of two
at most `sqrt(N)`. Each block caches its best `min(k, block size)` IDs.
Every discarded ID already loses to k IDs within its own block.

For each edit, compare the better of its old and new ranks with the old
local and global cutoffs, including the ID tie break. Store every change,
even below both cutoffs. Rebuild each affected local ranking once after the
batch. Reuse the last answer if every changed ID was and remains strictly
below the old global cutoff.

To select an answer, start with up to `p = min(k, 2 + floor(2Bk/N))` IDs
from each block. A block of size `s` contributes at least `s*k/N` IDs, so
there are at least k candidates. Sort them and check each block's first
omitted cached ID against the provisional kth ID. Expand every block that
can beat it to its full cached ranking, then sort once more if needed.
Adding candidates can only improve the cutoff, so all other omissions are
safe. Both passes concatenate blocks in ID order and use a stable descending
score sort. For `k = 1`, first-maximum selection suffices.

## Costs and limits

With `G = ceil(N/B)` blocks, construction takes at most `O(N log(N+1))`
time. An update with `u` edits and `d` rebuilt blocks costs
`O(u + d B log(B+1))` before global selection. Empty reads take constant
time. Selection starts with `O(G + k)` candidates and costs
`O(G + C log(C+1))` for `C` candidates after expansion. Skewed scores
can force expansion, and large k can bring C up to N. Scattered edits may
rebuild every block. Storage including scratch space is `O(N)` per engine.

## Replay

Run `python3 -B check.py` from this directory with CPython 3.10 or newer.
The checks compare interleaved engines with a full sort, exercise ties and
boundary cases, and verify saved answers after discarding the engines.
