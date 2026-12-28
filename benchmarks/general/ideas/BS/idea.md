# Skip a selector when both outputs agree inside the gate

A page `(a, b, g, p)` has two already available Boolean outputs, a gate and
a payload. The masks are plain nonnegative Python integers with aligned bits.
For each bit use `a` if both `g` and `decide(p)` have that bit set, otherwise
use `b`. Return the full list of integers in page order. The producer must
return a nonnegative integer and be deterministic, total and free of
observable effects. The contract concerns values, including order, with no
object identity requirement. Inputs remain stable throughout a call.

The direct packed expression is `b ^ ((a ^ b) & g & decide(p))`. Save its
intermediate `need = (a ^ b) & g`. A zero mask proves every eligible bit is
identical, so return `b` for that page without calling the producer. Otherwise
reuse `need` in the final two operations. This is exact for arbitrary
selectors. If any bit of `need` is set, selectors returning zero and that
single bit give different answers. No stronger whole-page omission follows
from these three input masks alone.

For example, `a=1, b=3, g=1` always returns 3 even though the gate is open
and the candidates differ. The `obvious` baseline only tests for an empty
gate or equal candidates. All three implementations use list
comprehensions and native integer operations, without per-bit Python work.

## Three uses and a cheap-loop crossover

Run `python3 -B experiment.py` and `python3 -B check.py` here with Python
3.10+. The fixtures control overlap to isolate the decision. They give no
estimate of its prevalence in real inputs.

* In monochrome printing, choose new ink or existing pixels inside the
  clip. The selector unions 16 stroke masks with `reduce(or_, ...)`.
* In scheduling, choose proposed or existing bookings in changeable slots.
  The selector intersects six availability calendars with `reduce(and_, ...)`.
* For a column of Boolean flags, choose revised or prior flags on editable
  rows in a sparse update. The selector uses built-in `sum` on distinct
  one-bit row masks. Disjointness makes addition equal to union here.

Each row compares the same 256 pages and all 256 answers. Counts are
direct → guarded. The table excludes optional planning. The obvious
baseline has the same calls, visits and blend operations as direct on these
fixtures, plus 512 tests. The final column counts pages that changed from
`b`, which can only be known after evaluating relevant selectors.

| Input | Calls | Producer elements | Blend AND/XOR | Mask tests | Changed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Printing, 256 bits | 256 → 64 | 4096 → 1024 | 1024 → 640 | 0 → 256 | 44 |
| Calendar, 96 bits | 256 → 128 | 1536 → 768 | 1024 → 768 | 0 → 256 | 128 |
| Flags, 24 bits, two terms, 64 skips | 256 → 192 | 512 → 384 | 1024 → 896 | 0 → 256 | 96 |
| One relevant bit per 256 bits | 256 → 256 | 512 → 512 | 1024 → 1024 | 0 → 256 | 256 |

Instrumentation records actual calls and tuple lengths. All producers
consume their full inputs. A reduction of k terms executes k−1 binary
operators. The counters for blend operations and tests follow from the
executed branches. Instrumentation and output comparison are outside the
reusable routines.

For N pages, Z skips and k elements per selector, the guard saves Z calls,
kZ input visits and 2Z blend operations for N extra bindings and tests.
As a transparent **work-count** comparison, count one event per input
visit, blend operation or mask test. Direct has (4+k)N events and guarded
has 3N + (2+k)(N−Z). The tie is Z/N = 1/(k+2). With two-term built-in
`sum` the tie is 64 of 256 pages. At 32, 64 and 96 skips, guarded counts
1664, 1536 and 1408 against 1536 direct. Holding 64 skips fixed, one term
loses by 64 events, two tie and three save 64. A known singleton can also
use a direct field load.

This event count excludes call and binding costs. For elapsed cost, the
avoided calls including their bodies and two final operations must together
exceed all extra bindings, branches and planning. The final operations
involve a zero operand on skipped pages and may be cheap. Native loops
can visit several elements for less than the cost of Python dispatch.
There is no measured time crossover here.

## Dispatch, costs and limits

Use `guarded(pages, decide)` for expensive decisions with plausible skips.
For cheap ones, `choose(pages)(pages, decide)` takes an indexable sequence.
Below 64 pages it goes direct. Otherwise it probes the midpoints of eight
equal ranges and uses the guard on at least four zero masks. This heuristic
adds one length check, eight index calculations and page reads, 16 mask
operations, eight mask tests, up to eight increments and a final threshold
comparison. Those pages are evaluated normally in the chosen pass.
No decisions are sampled and no plan is cached.

* With one relevant bit per page the guard saves nothing. The probe picks
  direct but still costs setup. With all gates zero, `obvious` saves even
  the first two operations per page, 512 in the check.
* A periodic layout can fool every probe. When only the eight probes
  qualify, guarded still calls 248 producers. When only those eight need
  work, the choice is direct and calls 256 instead of eight.

All paths read N pages and write N list entries. With masks of at most W
bits, blend work is O(NW) bit operations plus producer work, using O(W)
temporary bits outside producer and output. There is no index to maintain.
The examples assume the masks already exist. Packing new inputs could cost
a full pass over all lanes or creation of k masks per page and must be
charged if needed. Side effects, exceptions and observable call counts
invalidate omission.

The method combines familiar XOR-based masked selection, Boolean
observability, lazy evaluation and bitmap processing. The useful detail is
to put the branch at the existing intersection in the packed expression.
No novelty or timing claim is intended.
