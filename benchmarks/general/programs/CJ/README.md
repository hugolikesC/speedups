# Ordered summaries near a moving edit cursor

A sequence editor often changes nearby positions. Maintain a prefix through the
latest changed position and a suffix after it. Moving the split only repairs the
summaries it crosses. The same code works whenever adjacent summaries combine
associatively with an identity, including order-sensitive operations.

## Interface

`cases(seed)` supplies four immutable jobs. Each job is
`(tag, initial, edits)`. The initial sequence is nonempty. Edits are a tuple
of valid zero-based `(index, replacement)` pairs. Every replacement is
absolute. Each function returns a tuple of **all** answers in edit order,
including duplicates. Empty edits return `()`. No result precedes the first
edit. No future edit is inspected when computing an answer.

| Tag | Row | Answer after each edit |
|---|---|---|
| `text` | One character in an ASCII string of `(`, `)` and neutral `.` | Unmatched closing and opening counts, in that order |
| `route` | Tuple of quarter-turns (0–3) and local integer displacements x, y | Final heading, x and y from the origin facing east. Move first, then turn counterclockwise |
| `roster` | A nonnegative 168-bit weekly hours mask | Masks for hours covered by at least one and at least two shifts |

Routes and rosters start as tuples. The first three traces model local changes.
The fourth makes scattered changes to the same starting roster.

```python
from trial import direct, strong, optimized

job = ("text", "(..)", ((1, ")"), (2, "("), (2, "(")))
assert direct(job) == strong(job) == optimized(job) == ((1, 0), (0, 0), (0, 0))
```

## Algorithms and costs

* **Direct** uses a separate fused scan per application. It reuses an unchanged
  answer. A changed position costs O(n) for n rows.
* **Strong** builds an iterative segment tree after the first edit. For
  h = ceil(log2 n), its initial cost is 2^h − 1 joins. Later edits take at
  most h joins, stopping when a subtree summary is unchanged.
* **Optimized** keeps one array. At split p, entries through p summarize
  prefixes ending at each index. Later entries summarize suffixes beginning
  at each index. A sentinel supplies both empty ends. Before editing i, only
  positions strictly before i must have valid prefixes and positions strictly
  after i valid suffixes. Extend the appropriate side across the gap, install
  the new prefix at i and join it to the suffix at i+1. No old summary
  spanning the changed row is reused.

Text joins cancel left opens against right closes. Route joins rotate the
second displacement by the first heading before adding. Coverage joins union
the two coverage masks and add their intersection to the overlap masks.
These rules summarize concatenation exactly, so regrouping preserves order.

For n > 8 the split initially uses n+1 joins. Later unchanged edits cost
zero joins and leave the split fixed. A change d positions to the right costs
d+1 joins. A change d positions to the left or at the split costs d+2.
The method spends at most floor(n/4) cumulative joins above the per-edit
allowance h. Before exceeding that budget it builds the strong tree on the
current rows with the incoming edit applied, then stays there. For n ≤ 8
it uses the tree immediately. For m > 0 edits, a conservative total bound is
n+1 + (m−1)h + floor(n/4) + 2^h−1 joins, including a possible rebuild.
All methods require O(n) working space plus O(m) immutable answers with
these bounded summaries.

The split can lose on jumps, short sessions or frequent early stops in the
tree. It still pays for encoding, equality checks, cursor motion and any
rebuild. Insertions, deletions and changing aggregation rules require a
different update protocol. No state survives a call.

Run `python3 -B check.py` in this directory for seeds 1 and 2, independent
oracles, boundary moves, no-ops, reversions and saved replies. The printed
join counts include construction and fallback. They measure one kind of
work, with no conversion to elapsed time.
