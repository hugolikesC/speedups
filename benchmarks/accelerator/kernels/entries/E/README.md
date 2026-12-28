# Reusing repeated inputs and shifted top-k results

Create one processor with `kernel.make(score, post, initial, k, capacity)` and
call `apply(items, changes)` in order. Use `initial=None` for a plain score
and a field dictionary for a score taking a read function. A zero capacity
disables retention across calls except for field state. With `k=None` replies
contain all final values. Positive k selects positions by descending final
value, breaking ties by earlier position.

## Recognizing shared work

* A constant input has a known position order. For a possible short period,
  check up to three anchor distances through 1024. Verify every element in
  blocks of at most 4096 before using the pattern, including a partial tail.
* For clustered inputs, collect consecutive equal runs and their lengths.
  Abandon the index if the run count exceeds one sixth of the input length.
* Evaluate one period or one key per run. For ranking, each representative
  stands for an increasing sequence of positions. Within a tied score, emit
  periodic offsets in order for each cycle, or whole runs in order. Any
  representative below the first k already loses to k first occurrences.
* When the sequence fits, retain it with its values. Check for a prefix
  aligned with a slice of the other sequence in either direction. Verify
  the entire overlap before copying answers and evaluating the edges.

## Reusing a ranking after a shift

This shortcut transfers to any runtime with a verified contiguous region of
unchanged scores. Suppose the old kth winner had score t at position h.
A slice moving by d preserves each internal tie. Every surviving old loser
still loses to the pair (t, h + d), even if the kth winner has left the
window. Keep the surviving winners and any entering positions scoring above
t or scoring t at a position at most h + d. If at least k candidates remain,
they contain the full answer. Otherwise rank the current values normally.
The kernel attempts this when k plus the edge length is at most a third of
the new length. Comparing the slices and copying values still take linear
work.

## Bounded state and costs

Replacements precede all decisions. A read records the current key under the
field it used. An effective change invalidates these keys and discards the
ordered snapshot if any key is affected. A deterministic branch cannot change
until a previously read field differs. Old branch memberships may cause extra
invalidations. A full post table clears on its next miss.

An oversized scan can use direct evaluation or temporary dictionaries without
displacing a small working set. End samples guide this choice and never prove
equality. A misleading sample may miss reuse or add dictionary work. Frequent
edits, fragmented runs and nearly periodic inputs can also waste work.

For n inputs and b representatives, ordinary processing takes expected O(n)
work plus callbacks and cache maintenance, assuming constant-cost comparisons
and hashing. Ranking costs up to O(b log(k + 1) + k) with b = n on fallback.
A successful shift with f entering positions sorts at most k + f candidates.
With F fields and capacity C, retained space is O(F + C + FC), including
conservative reverse memberships. Source and post stores each hold at most C
keys. The ordered snapshot has length at most C. A broad invalidation or
compaction can touch O(FC + C + F) entries. A frame can use O(n) temporary
slots in addition to field and cache storage.

Run `python3 -B check.py` on Python 3.10 or newer. The checks compare full
answers with direct evaluation and stable sorting, examine retained bounds
and exercise shifts, ties, partial cycles, late mismatches and field changes.
