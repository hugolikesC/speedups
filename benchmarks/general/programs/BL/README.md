# Ordered rules over categorical records

Use a bit per rule occurrence to test a whole rule list one field at a time.
This applies when the fields are available before actions run, a guard
means **all** its equalities must hold, and many records share a rule list.

## Input and result

`direct`, `strong` and `optimized` take the same tuple
`(application, sizes, rules, batches)`. Use tuples for all sequences except
the record fields, which are bytes. Each field has 1–256 possible values,
numbered from zero up to its corresponding size minus one. Each rule is a
pair `(tests, action)`. Each test is a pair `(field_index, value)`.
Empty tests pass. Repeated identical conditions have no extra effect.
Conflicting requirements on the same field never pass.

Each batch `(position, remove, insert, records)` replaces that many rules
starting at the zero-based position by the inserted rules, then processes
its records in order. Use valid ranges. Each record is `(fields, initial)`.
The result is one tuple of answers across all batches. Duplicate rules
retain distinct positions. Every call builds its own state.

- `price` applies parcel adjustments in order. An action `(code, rate, fee)`
  changes the running cents by a percentage in basis points, rounds to
  the nearest cent with ties upward, then adds a fixed fee and floors at
  zero. Return final cents and the ordered ledger of codes and balances.
- `paint` returns all matching map strokes in draw order. An action
  `(ink, delta)` emits the ink and the initial width plus delta, at least one.
- `route` returns the first matching support queue, or the initial queue
  when no rule matches.

For example, a fixed fee before a discount affects the discount amount.

```python
from trial import optimized

fee = (((0, 1),), (1, 0, 100))
discount = ((), (2, -1000, 0))
job = ('price', (2,), (fee, discount), ((0, 0, (), ((bytes([1]), 1000),)),))
assert optimized(job) == ((990, ((1, 1100), (2, 990))),)
```

## Methods

The direct scan stops testing a rule on its first failure. The stronger
control packs each record into one integer and checks each rule with a
byte mask and expected value. If a field is required by every rule, it
partitions the rules into ordered buckets on that field. Edits compile
only new rows and reconsider the partition.

The index stores one integer for each possible field value. Bit i is set
when rule i accepts that value, including wildcards. A bit appearing under
two different explicit values of one field is removed from that entire
column. Skip columns that accept every rule. Intersect the remaining masks
for the record, trying fields with the smallest maximum survivor count
first. An empty intersection ends the search.
Each remaining bit satisfies every field. Extracting lowest bits first
restores rule order. Routing consumes only the first match. Edits replace
a contiguous range of bits in every mask and splice the actions identically.

## Costs and replay

Let F count fields, V sum their cardinalities, G count explicit conditions
and B count machine digits in a rule bitset. Initial indexing takes at most
O((G + V)B + F log F + N) work for N rules and O(VB + N + F) extra space.
Each record costs O((F + matches consumed)B) plus producing its result.
A splice costs the insertion's compilation, O(VB + F log F) for updating
and ordering masks, and up to linear work moving action references. Use
the larger bitset width across the edit. Many matches, wide domains,
frequent edits and very early routing matches can favor a scan.

Run `python3 -B check.py` here with Python 3.10+. It checks both seeds,
rule conflicts, empty inputs, shifting positions and preserved replies.
`cases(seed)` supplies tariff changes, road styling, ticket routing and
a dense repaint with frequent edits. The dense case exposes the cost of
enumerating many set bits. No future batches influence a decision.
