# Jumping silent runs for a few active keys

A succession of unrelated records can advance every active object by the same
amount of work. Store the common progress once. Keep a prediction for just
the next object that could produce output, plus a lower bound for all others.
The usual row needs only two bound checks and its own key operation. There is
no index over historical keys and no queue of cancelled predictions.

## Exact contract

`run(rows, emit)` consumes rows `(amount, key, op, arg)`. Amounts are
nonnegative integers. Keys are arbitrary integers. Start with no active keys.
Each row first adds its amount to the age of **every** active key. For a rule
with cumulative count `rank(age)`, report every newly reached ordinal as
`(row_index, key, "event", ordinal)`, with rows indexed from zero. Within a
row, process keys in insertion order, then ordinals in increasing order.
Amounts are atomic batches. Applications requiring a merge by sub-row
crossing time would need a different output order.

Then perform exactly one operation.

* `bind` sets the key's rule to arg and starts at age and count zero. Replacing
  a live binding keeps its position.
* `read` reports `(row_index, key, "read", (age, count))` if active.
* `drop` forgets the binding if present. Reads and drops take arg `None`.
* `move` transfers a live binding to an unused key arg at the end of the
  order. Later reuse of the old key is independent.

Output is streamed to a non-reentrant sink. The final ordered tuple contains
every live `(key, rule, age, count)`. Rule objects are immutable. Rank starts
at zero, is nondecreasing and takes finite integer values. `select(j)` for a
positive ordinal must give the first age with rank at least j, or `None` if
unreachable. All rule parameters in the examples are positive integers.

| Ordinary use | Exact summary after u units | First age for ordinal j |
|---|---|---|
| Plan preview frames for selected media tracks after blocks of input samples | Cadence, floor(u × rate / period) | ceil(j × period / rate) |
| Report capacity growth of optional columns as records are appended | Doubling, number of thresholds first, 2 × first, 4 × first, … reached | first × 2^(j−1) |
| Notify pending range requests as an archive reader consumes bytes | Once, 1 if u ≥ limit and 0 otherwise | limit for j = 1, then unreachable |

The planning layer skips no required image processing, allocation or byte
transfer. Those costs remain. The rule and age recover silent state too. For
example the cadence residue equals age × rate minus count × period.

## Why jumps are exact

Let x be total input progress. A slot born at b has age x − b. For count q
already reported, its next threshold is b + select(q + 1), with unreachable
treated as infinity. If x reaches that threshold, one rank call gives the end
of the exact ordinal range to emit. The identity applies across any number
of silent rows and does not depend on numeric continuity of the keys.

The front stores an optional named slot with exact threshold F and a scalar
R no greater than any other threshold. If present, F ≤ R. Without a named
slot R bounds all slots. Missing bounds represent infinity.

1. If x ≥ R, visit the live map in order, process due slots and rebuild the
   front. Equality matters. Two keys bound to Once(1) both fire on the first
   unit. Returning only the named one at equality loses a required event.
2. Otherwise only the named slot can be due. If x ≥ F, process it alone,
   retain R and offer its new threshold. Otherwise all counts remain exact.
3. A new earlier minimum displaces F into R. Other offers lower R as needed.
   Without an owner, accept a new one only at or below R. Removing the owner
   leaves R in force. Removing another slot may make R early, never late.
   A move updates the owner's name. Thus even a stale bound only causes an
   extra ordered scan. It never authorizes an output by itself.

Two consecutive requests for full scans trigger 32 direct rows starting with
the second. Forecasts are ignored in this block and rebuilt during its last
pass, including subsequent edits on that row. This online heuristic reduces
prediction work in dense stretches. It can guess badly after a short burst.

## Accounting and limits

`direct` already handles a whole batch with one rank call per live key.
`per_key` checks each slot's threshold every row and ranks only due slots.
`jump` additionally uses the front. All modes pay for every input row,
every key operation, every output and the final active state. No run lengths,
future rows or precomputed key dictionary are supplied. Every mode allocates
a slot on bind. A move takes two map operations. A singleton jump adds one
lookup and a constant-size temporary pair.

Let D be the sum of live counts before row operations and A their peak.
Direct and per-key perform D visits. With H singleton jumps, W ordinary full
scans and B eager rows, jump visits at most H + A(W + B) slots. A non-emitting
ordinary scan requires an earlier deletion or replacement that invalidated
a bound. Work is O(rows + visits + outputs + final keys) with expected
constant-time map operations and fixed-cost rules and integers. Large
integers, custom rules and output sinks carry their actual costs. Working
storage is O(A + 1) records, including one deadline per slot and three fields
for the front. The demonstration alone collects output lists to check exact
equality. It regenerates the same stream for each mode.

The break-even test against per-key is whether saved visits and local due
tests outweigh both global tests, front offers and edit checks, singleton
lookups and any extra rank or select work during fallback. Count each with
its own application cost. Against direct also credit saved rank calls and
charge all predictions. A tiny D, common ties, frequent invalidations or
output on every row can erase the benefit. A single constantly active key
can be simpler to process directly. An alternating tie and singleton can
defeat the consecutive-scan guard. Unannounced changes of identity, negative
progress and state changes depending on the skipped input contents violate
the contract.

## Differential results in operation counts

Every run compares the complete ordered outputs and final state. Direct and
per-key both visit D slots. The three rank columns show actual calls to the
rule. Events and successful reads are paid by all three modes.

| Stream | Rows | D | Jump visits | Direct ranks | Per-key ranks | Jump ranks | Events | Reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Cadence | 12,300 | 147,522 | 651 | 147,522 | 101 | 101 | 101 | 257 |
| Doubling | 8,200 | 65,564 | 553 | 65,564 | 91 | 323 | 92 | 171 |
| Once | 4,104 | 32,796 | 36 | 32,796 | 8 | 8 | 8 | 86 |
| One hot slot | 520 | 4,124 | 512 | 4,124 | 512 | 512 | 512 | 10 |
| Replace earliest | 520 | 4,124 | 0 | 4,124 | 0 | 0 | 0 | 0 |
| Replace two | 520 | 4,124 | 2,040 | 4,124 | 0 | 0 | 0 | 0 |
| Dense | 392 | 3,100 | 3,072 | 3,100 | 3,072 | 3,072 | 3,072 | 8 |
| Alternating | 520 | 4,124 | 2,304 | 4,124 | 768 | 768 | 768 | 10 |

Cadence has 12,043 distinct keys, 231 moves and at most 12 live slots.
Jump performs 12,300 rest tests and 12,250 first tests, 600 slot due
tests, 663 offers, 243 edit checks and 51 extra lookups. Both predictive
modes make 12 bind and 101 refresh select calls. The 651 visits include
50 scans of 12 slots and 51 singleton jumps. Comparing visits alone would
miss these costs.

Replacing two early slots forces 255 stale scans with zero events. Dense
output forces all 3,072 writes even with 372 fallback rows. In the alternating
case 256 singleton rows separate 256 scans and prevent fallback. These are
reasons to keep the direct and per-key implementations available.

## Reproduction

Run `python3 -B experiment.py` and `python3 -B check.py` in this directory
with CPython 3.10 or later. The latter uses a separate unit-at-a-time
implementation for small cases, including mutable carry and explicit
doubling. It also checks a closed-form jump of 10²⁴ units.

The method combines familiar cumulative counters, inverse threshold queries,
lazy offsets, discrete-event simulation and caching the minimum of a small
set. Priority queues and tournament trees are alternatives for larger active
sets. No novelty or elapsed-time claim is made.
