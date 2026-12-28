# Ordered rules under changing offers

**The learned method is a useful niche optimization.** Learning the last two failure
reasons works well when private failures persist. The mask stage has a
stronger guarantee than the predictor. Against the same predictor without
masks, it cannot increase the set of predicate callbacks. Against a simple
static ordering, the combined method can lose by a wide margin.

## Why the mask guarantee holds

Compare `Program` in its Pair and Groups modes from identical rules. Each
skipped row has a retained hint known false on **this** record. Pair would
therefore fail within its two hints and would never train that row. All
other rows see identical Boolean values, so their hints evolve identically.
The argument extends over block resets and identical splices. Actions,
positions and stopping points agree. Groups requests a subsequence of the
Pair probes, hence a subset of the distinct keys after memoization. There
is still a price for clearing and updating masks. This argument relies on
the implementation leaving the hint pair unchanged on a hint hit.

## Independent application and controls

Retail offers require basket features and department availability. A passing
offer applies a percentage and then a fixed deduction, rounding down to
cents. Some offers stop the sequence when the running subtotal reaches
a floor. Reversing two offers can change the amount. The 96-row catalog
includes an unconditional offer, a duplicate offer and a repeated predicate.
For each of 36 baskets, two departments are available and each private
requirement has a 10% chance of failing. Edits alternate insertion and
deletion before each basket, including edits around block boundaries.

* Memo keeps source order with one result per distinct predicate per record.
* Eager counts how many rows mention each key within each 32-row block.
  It stably moves keys shared by at least two rows before private keys.
  No selectivity samples, callback costs or future records are used.
* Covered adds a 32-bit occurrence mask per shared key at compilation.
  On a current false result it clears every remaining occurrence containing
  that key in the block. Private failures clear one bit.
* Shared and Indexed are the deferred versions of Eager and Covered.
  They use Memo until the first call that encounters a rejection, then
  compile on the following call. Every edit discards compilation.
* Pair and Groups use the reviewed implementation unchanged. The independent
  oracle evaluates the original guards and emits every intermediate subtotal.

A compiled mask describes membership, never a prediction of truth. Testing
only the lowest surviving occurrence preserves action order, duplicates and
early stopping. Compilation can inspect later guard structure but does not
invoke later callbacks. All approaches require pure total predicates over
the unchanged basket. Eligibility depending on the running subtotal would
invalidate per-record memoization and this comparison.

## Work on equal outputs

Each cell is **predicate callbacks / predicate reads including memo hits /
rows examined**, summed over all 36 calls including training. One distinct
key tested in one record means one callback and one memo insertion.

| Method | Baskets | Three-way cycle | Local failures | Edited baskets |
|---|---:|---:|---:|---:|
| Memo | 10179 / 11964 / 2965 | 13032 / 19440 / 3456 | 8640 / 8640 / 3456 | 9611 / 12198 / 2992 |
| Eager | 2902 / 5663 / 2965 | 72 / 6480 / 3456 | 8748 / 19008 / 3456 | 2985 / 6128 / 2992 |
| Covered | 2808 / 3877 / 1365 | 72 / 216 / 324 | 8748 / 19008 / 3456 | 2834 / 4056 / 1363 |
| Shared | 3015 / 5760 / 2965 | 432 / 6840 / 3456 | 8745 / 18720 / 3456 | 9611 / 12198 / 2992 |
| Indexed | 2925 / 4007 / 1390 | 432 / 663 / 411 | 8745 / 18720 / 3456 | 9611 / 12198 / 2992 |
| Pair | 4557 / 8105 / 2965 | 13065 / 25470 / 3456 | 4344 / 4656 / 3456 | 7245 / 10425 / 2992 |
| Groups | 3976 / 6188 / 1585 | 13065 / 25470 / 3456 | 4344 / 4656 / 3456 | 7119 / 9799 / 2492 |

Baskets produced 511 actions with 16 stops. Edited baskets produced 495
actions with 14 stops. All methods agreed on every trace, final state and
stop. The cycle produced 216 actions and the local case none.

**Why the cycle fails.** Ninety offers each have four unique passing
conditions followed by the same three campaign conditions. The one false
campaign condition rotates every record. Six unconditional offers still
apply. From the fourth record, both previous failures always pass. The current
failure has fallen out of every pair, so Groups relearns it separately in
all 90 rows. It performs 3,150 registrations, 2,970 evictions and 3,150 mask
clears without skipping a row. Eager needs just 1, 2, 3 distinct callbacks
in each triple of records. Covered keeps that total and reduces 6,480 reads
to 216 by testing only one guarded offer per block. This separates the
benefit of predicate ordering from the benefit of row elimination.

**Counterexample to compiling by frequency.** In Local all three shared
conditions pass. Each offer has one failing private condition, fixed for
nine calls before moving to the next of four. Groups uses 4,344 callbacks
against Covered's 8,748. Pair gives the same savings without the 3,360
group clears. A common condition need not be selective.

## Costs and choice

* Each method initially packs 96 row references. On baskets, Groups enters
  100 blocks, initializes 96 hint slots and performs 1,521 bit selections,
  1,024 clears, 413 registrations and 228 evictions. Against Pair, grouping
  saves 581 callbacks, 1,917 reads and 1,380 row visits.
* Eager and Covered compile 96 rows in two passes over 473 terms. This
  costs 946 term inspections, 472 row-distinct tally increments across
  396 temporary block/key entries, and 840 appended or extended term
  references. Covered adds 106 mask updates across 29 masks. Its 94 saved
  callback bodies, 1,786 saved memo reads and 1,600 saved visits versus
  Eager must cover those updates, 1,365 bit selections and 854 clears.
* In the cycle, Covered examines 1,260 terms in compilation, counts 630
  incidences and moves 990 references. Its extra 270 mask updates, 324 bit
  selections and 108 clears buy 6,264 fewer reads and 3,132 fewer visits
  over Eager with the same 72 callbacks.
* Under 36 edits, Covered recompiles 3,474 rows, scans 34,490 terms,
  moves 29,944 references and updates masks 4,546 times. The flat lists
  pack 114 slots in total, retire 18 and shift 2,028 references.
  Deferral avoids all compilation here. Groups preserves intact blocks,
  packs 976 slots, retires 880, checks 134 directory entries and shifts
  35 block references. It also initializes 554 hint slots and registers
  820 failures with 74 individual evictions.

These are logical counts, excluding allocator details, test instrumentation
and the independent oracle. A callback body and its memo access are separate
costs. Compilation and disposal take linear work in rows plus guard terms
under ordinary dictionary costs. Retained compiled storage scales with that
same sum. The two-hint approach only requires extra storage linear in rows.
Each method also needs the current memo and output trace. Cheap tests or a
stop before a long unused suffix can make setup dominate. Prefer coverage
for stable catalogs with broadly rejecting shared conditions, recent hints
for repeated private failures, and flat memo for one-shot catalogs.
No elapsed-time claim follows from the counts.

## Reproduction

Run `python3 -B independent.py` for the independent methods. With the
reviewed `experiment.py` on the module search path, also run

```sh
python3 -B -c 'from experiment import Program, Counts; import independent; independent.run((Program, Counts))'
```

The comparison checks complete saved replies after subsequent calls, edits
and engine release. It tests subset relationships on observed callback
keys, equal training counts in Pair and Groups, and additional cases with
negative and repeated keys, duplicate stops, empty catalogs and restoration.
