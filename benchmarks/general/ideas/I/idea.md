# Try the check that failed near the last edit

A script checks four candidate layouts, schedules or images. Each candidate
has a different starting position. The problem often moves with it. Keep
the distance from the start to a failing check and try that distance first
on the next candidate. **If this ever costs one extra check, stop guessing.**

On the three examples, the first four requests took 20 instead of 68 checks,
17 instead of 40, and 26 instead of 89. Both sides knew the starting position.
These are predicate counts. No elapsed times were collected.

## Using it

Run `python3 -B experiment.py` for the demonstration and `python3 -B check.py`
for the exhaustive checks. Both use Python 3.10 or later.

```python
from experiment import Probe, programs

accept = Probe()
def fits(line):
    return len(line.expandtabs(8)) <= 54

kept = [i for i, (start, lines) in enumerate(programs())
        if accept(lines, fits, start)]
assert kept == [4]
```

The result of each call is the Boolean conjunction of the checks on a
stable, indexable sequence. Empty input passes. All checks and field accesses
must be deterministic, total, free of observable side effects and safe in any
order. The outcomes may be strongly correlated. Process requests sequentially
and keep their original order. If callers need the first error message,
ordered callbacks, exceptions or every failed field, use the direct path
appropriate to that contract.

To apply several different checks to one record, pass the sequence of
checks as the fields and `lambda check: check(record)` as the predicate.
Keep any mandatory cheap prerequisites outside the reordered group.

The caller supplies the starting field already associated with the request.
It must be in range, or zero for an empty input. Use the default zero if
finding a useful location would itself require a scan. `direct` checks from
that position to the end and wraps to zero. Passing a poor start can be far worse than
starting at zero.

## How much can a bad guess cost?

Rank means zero-based position in that circular order. The first request
uses the direct order. Record the rank of the rejection, or zero on success.
If this rank fits the next request and is positive, test just that field
first. A rejection proves the entire conjunction false. A pass leads back
to the original order, skipping the field already checked. Length changes
are allowed. No check is repeated within a request.

Consider the first rejecting rank `r` in the direct order and the proposed
rank `d`. There are three possibilities.

* A rejected proposal costs one check and saves `r`, even if an earlier
  field also fails.
* A passing proposal with an earlier rejection (`r < d`) costs one extra check.
  Disable speculation permanently for this instance.
* Otherwise the costs in calls are equal. This includes every all-pass row.

Thus **every prefix of a session costs at most one more predicate call than
direct with the same starts**. This bound is sharp. With opaque fields, at
the first departure from direct order, only the displaced next field might
fail. A deterministic algorithm that must be correct for arbitrary fresh
inputs cannot rule this out using previous replies.
The bound applies to calls and says nothing about the price of a call.

For very uneven sizes, `Probe(limit_size=True)` permanently declines the
first proposal longer than the starting field. If work is charged by field
length, a rejected proposal then costs at most the first direct field.
Over a session the extra input units are bounded by the first field's
length on the sole paid miss, or zero if there is no such miss. This argument
requires cheap, stable lengths. It does not bound arbitrary callback costs.

## Cold starts and short runs

Each table cell shows direct calls followed by probe calls for a fresh run
of that length. In each application four candidates fail and a fifth passes.
Every strategy returns the same ordered verdicts including that final pass.

| Application | 1 request | 2 | 4 | 5 | Input units on 4 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Conference program | 17 → 17 | 34 → 18 | 68 → 20 | 148 → 100 | 1,724 → 599 characters |
| Event staffing | 13 → 13 | 26 → 14 | 40 → 17 | 96 → 73 | 960 → 408 hourly entries |
| Image coverage | 23 → 23 | 44 → 24 | 89 → 26 | 185 → 122 | 28,480 → 8,320 bytes |

The first starts at a pasted workshop block in an 80-line program. Closing
notices overflow a 54-column preview after tab expansion. The second starts
on the proposed first day of a 16-day event in a 56-day calendar. Demand
ramps up, then an outside crew covers the peak but a different conflict
appears on opening day. The third starts at the top of a placed graphic.
Several of 96 separately stored mask rows have too many transparent pixels.
Their positions vary slightly between placements. Each input is a complete
candidate. The start gives no certificate that any field is valid.

Input units sum the lengths actually passed to predicates. For the program,
the expanded strings also shrink from 1,928 to 659 characters in total.
Input units exclude those strings, comparisons, indexing and interpreter
overhead. Fixture generation and audit counters are separate from the
reusable method.

## Costs and counterexamples

Construction initializes two slots, an integer rank and a size-option flag.
There is no training scan, sorting or saved input. The first call saves no
checks. Each active call can write the rank once. A successful jump needs
one index calculation and one predicate, with no rank write. A passing
proposal can require two range searches and extra index arithmetic.
Each search uses at most two ranges without copying the sequence. The size
option adds two length reads and one extra field lookup per proposed jump,
plus a second extra lookup when it declines. The demonstration counts
jumps, immediate rejections, paid misses, rank writes, size comparisons and
searches in that order. For the four program requests these counts are
`3, 3, 0, 1, 0, 1`. For staffing they are `3, 2, 1, 2, 0, 2`.

For checks of equal cost `c`, four program requests save `48c` in callbacks.
That is the break-even budget for extra setup and scheduling. With uneven costs,
compare the actual work skipped with the added work. Cheap checks or
mostly passing inputs can favor direct execution.

Other controls try the last absolute failure, the same relative rank with
unlimited retries, or a full rotation starting at that rank. A fixed guess
one quarter of the way through the sequence was added after inspecting the
examples. It costs only 5 calls on staffing and 4 on masks but 72 on programs.
It is a useful counterexample to treating adaptation as the best choice.

* An isolated bad title causes shutdown. The probe uses 56 calls, direct
  uses 55 and unlimited retries use 40. With a steadily retreating failure,
  the corresponding counts are 11, 10 and 13.
* When the failure moves forward one field each time, rotation uses 15
  calls against 42 for the probe. On the abrupt reversal it uses 36 against 6.
* If the first absolute field always fails, ordinary order costs 4,
  the misleading starts cost 92 and the probe costs 93.
* In the wide-row control both ordinary order and the probe make five calls.
  Repeatedly rejecting a long field hides an earlier cheap failure. Work
  grows from 80 to 24,608 input bytes. The size option restores 80 bytes
  at one comparison, but also declines the useful program shortcut.

## Checks beyond the examples

With one uniformly located hidden failure at a fixed relative rank among
32 fields, the first request needs at least 16.5 checks on average. Along
an all-pass path an exact algorithm must eventually test every field.
Each later request still needs at least one check since it could pass.
The probe attains this lower bound over 32 four-request scripts, using 624
calls versus 2,112 for direct. Unlimited retries and rotation also attain
624. This argument assumes that only a check reveals a fresh field's truth,
that starts reveal nothing about the hidden rank, and that the algorithm
must remain exact on arbitrary streams.

The second enumeration gives each of four requests an independent choice
of one failing rank among eight fields or an all-pass result. All eight
methods use 128,304 calls across the 6,561 scripts. The probe wins 998,
ties 1,041 and loses 4,522 against direct. The bookkeeping remains. A
separate 92,948-transition check covers multiple failures, every legal
start on small inputs, length changes, disabled states and the size bound.

Short-circuit evaluation, predicate ordering in query engines, move-to-front
search and remembering the last failed constraint are familiar techniques.
This experiment combines a position relative to an edit with a limit on
actual extra checks. It makes no priority claim.
