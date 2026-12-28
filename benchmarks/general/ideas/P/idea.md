# Proving a report survives a changed input

Many rows in a report depend on the same integer. A one-pixel viewport
change can affect hundreds of layout formulas while leaving nearly every
column count alone. The same issue arises with order quantities and video
playheads. Here the program itself supplies a proof of when an answer can
be reused. Editing the source requires no walk over the affected rows.

Run `python3 -B experiment.py` and `python3 -B check.py` with Python 3.10
or later. The first prints deterministic work counts and compares all
ordered results. The second checks interval endpoints independently and
also compares with hand-fused formulas. Neither command measures time.

## Contract and example

`Report(programs)` takes an immutable ordered tuple of row programs.
Calling it with a built-in integer returns the full ordered tuple of
integer results. Each row starts from that same integer. Each stage
selects a triple `(a,b,d)` using the current row value `t`, then produces
`(a*t+b)//d` with exact Python floor division. Parameters are integers,
`d > 0`, and multipliers may be negative or zero. A stage
`(cut, left, right)` uses the left rule for `t < cut` and the right rule
otherwise. A missing cut selects the right rule unconditionally.

```python
from experiment import Report, affine

# Subtract a margin, clamp to zero, then fit 80-pixel items.
row = (affine(b=-24), (0, (0, 0, 1), (1, 0, 1)), affine(d=80))
columns = Report((row,), mode="index")
assert columns(350) == columns(423) == (4,)
assert columns(424) == (5,)
```

The only editable dependency is the source. Rebuild the report if its
program changes. Intermediate values, branch choices and side effects
cannot be observable outputs. Concurrent mutation and floating-point
rounding are outside this contract.

## How validation works

Evaluate a demanded row once, recording the branch and rule at each step.
Starting at the exact result, propagate an inclusive interval `[L,H]`
backward. The accepted stage inputs are exactly those satisfying

```
L*d - b <= a*t <= (H+1)*d - 1 - b
```

For negative multipliers negate and swap the bounds. Divide the lower
bound upward and the upper downward by the positive magnitude. For a
zero multiplier the witnessed constant already lies in the interval,
so either input direction is unbounded. Intersect with the observed
branch, including the cut on the right. Infinity marks an absent bound
and never enters a division. By induction the resulting interval gives
exactly the starting integers following this path and producing this
result. The interval stays anchored until a fresh proof replaces it.

A miss can produce the same answer by another path. Join two certified
integer intervals for equal results when they overlap or touch without
a missing integer. The proof then covers both paths. Intersect row
intervals in groups of eight and intersect those groups at the root.
One successful root test validates the whole report. On a miss, only
failing groups need row tests. Recompute just the invalid rows, refreshing
their proofs even if their results stay equal. A changed output creates
a fresh tuple so earlier replies keep their meaning.

When the whole tuple stays equal, the adaptive mode can also keep one
disjoint old root interval for that same tuple. This second interval
needs no second payload. It is cleared whenever the tuple changes.
Filling a gap would be unsound. Two observations of
`int(x == 0)` at −1 and +1 agree, yet zero has a different answer.

## Controls and admission

All strategies answer only requested reports, skip unchanged sources,
preserve duplicates and handle idle edits. They need no future inputs.

* `direct` runs each requested row on every changed source.
* `cutoff` caches every intermediate. Meeting the old value at a stage
  proves that the entire remaining row will be unchanged.
* `flat` builds proofs on first demand and tests every row on changes.
* `path` groups the proofs but keeps a single path per row.
* `index` also joins adjacent equal-result intervals.
* `auto` first observes two distinct demands per report using direct
  evaluation. If at least three quarters of rows agree it builds the
  index on the next changed demand. Otherwise it stays direct. It also
  uses the spare root. Two successive changes missing over half the row
  proofs retire the index before rebuilding it again. These choices
  affect cost only. Agreement in the pilot never authorizes reuse.

The fused control in `check.py` uses straight application formulas with
precomputed constants. It removes redundant clamps in layout, fuses
case and pallet ceiling divisions and stops at zero remaining stock
demand. It also computes media time directly with trim and end holds.

## Work observed

Each main stream has six reports of 64 rows, 288 request batches and
35 source changes. Changes occur on batches with no requests. There are
402 report calls, 288 exact repeats and 114 calls requiring a first or
different input. Two reports stay undemanded. The 25,728 ordered scalar
positions therefore require only 7,296 row evaluations even for direct
recomputation. These counts already credit the baseline for inactivity.

| Source and output | Direct stages | Cutoff stages | Auto rows | Auto forward stages | Reverse stages | Fused divisions | Auto divisions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Viewport width to card columns | 51,072 | 38,955 | 862 | 6,034 | 2,450 | 14,592 | 2,424 |
| Order size to pallets | 80,256 | 78,271 | 864 | 9,504 | 3,872 | 29,184 | 8,544 |
| Playhead to clip frames | 51,072 | 43,525 | 949 | 6,643 | 3,059 | 14,592 | 3,577 |
| Low order size near stock exhaustion | 80,256 | 56,473 | 977 | 10,747 | 5,115 | 19,939 | 9,283 |
| Playback steps and reverse seek | 51,072 | 45,707 | 7,296 | 51,072 | 0 | 14,592 | 14,592 |

The first three streams move by one pixel, unit or millisecond per
revision. Layout compares independent card configurations. Each pallet
row has three assembly levels with independent stock and loss allowances.
Media rows choose clip-local sample frames, including reversed clips.
The fine media sweep spans only 35 ms. The last row instead steps
forward by 40 ms and backward by 80 ms. Auto declined the index there.

Division counts include forward and inverse integer divisions with
non-unit divisor in the rules. They exclude control and indexing arithmetic.
These are counts of specific operations on synthetic inputs. They do
not establish elapsed speedups.

## What the shortcut costs

For a report of `n` rows, `D` stages in total, and longest row `d`,
constructing a first set of proofs costs one forward and one reverse
pass over `D` stages plus linear indexing work. A whole-report hit takes
one or two interval tests. A root miss tests `ceil(n/8)` groups, then
at most eight rows per failing group. Only invalid rows run their stages.
Refreshing intersections revisits the failing groups and the group
directory. Changing even one answer can require copying all `n` references.

The index holds one interval per row and group, one root and at most
one spare root. With four indexed reports this is 256 leaf intervals,
32 groups, four roots and up to four spares. This is linear storage plus the current answer tuple,
a temporary trace of at most `d` stages, and linear worst-case scratch
for affected indices and constructing a new result. Cutoff keeps `D`
intermediate values. Integer operations can cost more for wide values.
The examples prepare 384 static row descriptions or 384 fused formulas
up front. None has a result or a proof at construction.

For layout, auto compared 256 pilot entries, built or refreshed 350
row intervals, tested 1,302 intervals and read 1,488 child intervals
during intersection. It materialized 3,968 tuple slots and 3,456 temporary
output slots. Flat validation used 7,040 interval tests. Immediate
indexing needed 1,438 tests plus 1,616 intersection inputs, but on the
seek trace it needed 8,030 tests plus 8,208 inputs. Grouping can lose.

The printed counters keep unlike work separate. Each reverse visit
also represents one trace entry written. Each interval test or join
check uses at most two endpoint comparisons. A successful join also
takes a minimum and a maximum. `combined` counts input
intervals to intersections. `equal` counts stage or row comparisons,
`init_slots` counts initially allocated cell or interval slots, and
`ids` counts temporary group and row IDs. `slots` counts new answer tuple
positions. `scratch` counts their temporary writable positions. Every
strategy also assembles the same 402 outer references in a main stream.
These counters describe algorithmic work, excluding measurement code,
allocation internals and loop dispatch.

Break-even requires the cost of skipped forward work and avoided output
construction to exceed the extra cost of tracing, reversing, validation,
pilot comparisons, copying and maintaining the index. For example, against
cutoff on layout the saving is 32,921 forward stages, against which to
charge 2,450 reverse stages and the other work above. A single constant
exchange rate for stages, comparisons and storage would be misleading.

## Where the proof matters and where it fails

* On 36 alternating inputs through two touching equal-result regions,
  `path` evaluates 2,304 rows. Joining the regions reduces `index`
  to 128 evaluations. With an exception at zero, joining is forbidden.
  Auto evaluates 256 rows including its pilot, then gets 16 root and
  16 spare hits while alternating between the two sides.
* The three-region example exceeds this capacity. Auto retires the
  index after two broad misses. If exactly half the rows have those
  gaps, retirement never triggers. On `mixed`, 2,496 forward stages
  come with 2,240 reverse stages, 2,441 interval tests and 2,448
  intersection inputs. Cutoff needs 3,488 forward stages and no proofs.
* In a three-request pallet session the last request builds proofs
  that are never used. Auto performs 1,728 divisions versus 768 fused.
  On cheap changing rows it declines after 64 comparisons. An early
  jump can also make it decline before a later stable period.

This combines familiar ideas from demand-driven incremental computation,
early cutoff, weakest preconditions, path conditions and interval indexing.
It assumes pure integer rules known to the evaluator. An opaque function,
a second changing input or a changed rule needs a separate proof.
