# When to build a reverse index

A change at the start of a long pipeline can reach every stage, or stop after
one comparison. Buying an index for every stage charges for both possibilities.
Here each distinct link layout earns its own index from the work its callers
actually encounter. The decision needs neither a reuse forecast nor the
current cost of a lookup in a directory that does not yet exist.

In the isolated service outage example, all ten stages receive changes, yet
only one gets an index. Across 160 complete reports the routing charge is
20,004 units against 42,746 with direct scans and 34,960 with eager indexing.
The units below count operations. They do not predict elapsed time.

## Try it

Run `python3 -B experiment.py` and `python3 -B check.py` with Python 3.10 or
later. The first compares every answer against a fresh calculation on each
real source revision. The second also gathers independently by destination,
tests shared layouts and retained snapshots, and checks the cost inequality
on 1,296 four-request traces at 12 prices each, giving 15,552 cases.
Use `python3 -B experiment.py --details` for the complete counters in JSON.
Missing count fields are zero.

```python
from experiment import Pipeline, Stage

links = ((0, 0, 2), (1, 0, 1), (1, 1, 3))
packs = Stage(2, links, lambda i, units: (units + 3) // 4)
pipe = Pipeline([3, 2], [packs])
old = pipe.value()
assert old == (2, 2)
assert pipe.apply({1: 3}) == (3, 3)
assert old == (2, 2)
```

## Contract and reuse

The source is a fixed-width sequence of plain integers. An edit maps valid
zero-based slots to replacement integers. Each stage has a fixed output
width, an immutable tuple of valid (parent, destination, integer weight)
triples and a pure total integer function of destination and weighted sum.
A destination without links has sum zero. Repeated links count repeatedly.
Each call returns the complete final tuple in slot order. With no stages
the output is the source. Structure, weights and functions stay fixed for
the lifetime of the pipeline. Construct a new pipeline if they change.

All three policies maintain the same intermediate sums and outputs. For each
changed parent, the contribution to a linked destination changes by weight
times the parent's difference. Sum these differences before evaluating the
destination once. Exact integer addition allows either traversal order,
including cancellation. Propagate only changed outputs. By induction every
stage agrees with a full rebuild. An unchanged final tuple can be returned
again. Floating point summation, observable callback order and functions
reading undeclared inputs would break this argument.

**Direct** scans the forward links at each reached stage. **Eager** builds
all reverse lists at setup. **Online** starts with scans and can buy once.
After buying, both indexed policies can still scan. Sharing one immutable
link tuple between stages of equal input width shares a directory and one
purchase decision, even when their functions differ. Their actual values
stay separate. The registry uses object identity and retains the links, so
it never hashes the graph or confuses recycled IDs. Distinct equal tuples
get separate decisions. Source edits never require directory maintenance.

## The rule

For one layout let N be its number of parents, E its link count, k the
number of changed parents and D their total number of outgoing links.
A request here is one nonempty change set reaching that layout. The
following routing tariff gives each listed operation one unit.

- A direct scan costs d = 1 + E for a dispatch and E link tests.
- Indexed routing costs p = 1 + k + D for a dispatch, k list reads and D
  visits. An owner can pay c = min(d,p). Define r = d − c.
- The one-time price B = 2N + 4E includes N bucket creations, E forward
  visits, E bucket accesses and E appends. It also reserves N bucket
  releases and E link-reference releases.
- The policy pays one choice per request. Before owning the index it also
  pays D increments to learn the missed saving from the scan. After buying,
  it pays k length probes to choose the cheaper route. If k ≥ E or every
  parent changed, scanning cannot lose. Skip probes and metering in that
  case, even without an index.

Keep S, the sum of missed savings while scanning without an index. A known
lower bound on c is L = 1 + min(k,E), tightened to d when every parent
changed. **Buy before the first request with S + d − L ≥ B.** Otherwise
scan and add max(0, E − k − D) to S. The test uses only prior savings
and current sizes. The activation pattern depends on exact outputs, so
every policy faces the same requests even when several stages share links.

The ordinary break-even test with advance knowledge would buy if the sum
of savings exceeds B. The online test can buy on a disappointing request.
Its reserve L is important because testing a new index also costs work.

## Bound

Sum c and r over one reached layout to get C and R. With free decisions and
perfect foresight, the least routing charge is C + min(B,R). Moving a
purchase to the first request cannot hurt when scans remain available.
This comparator chooses between direct traversal and one permanent
directory per layout. It has no eviction or cross-layout capacity limit.
Layouts never reached cost zero for both the online rule and hindsight.

Write h for a policy's extra choice and metering charge. On a pre-purchase
scan, h ≤ 1 + D ≤ c. On an indexed decision, h ≤ L ≤ c. Let H sum h.
Before purchase, S always stays below B since r ≤ d − L. If no purchase
occurs, R < B and cost C + R + H is at most twice the comparator.

For a purchase on request j, let S exclude j. The cost is C + S + B + H.
If R ≥ B, use S < B and H ≤ C. Otherwise use
B ≤ S + dⱼ − Lⱼ and H − Lⱼ ≤ C − cⱼ, because the triggering request
pays only the indexed decision charge. This gives

```text
C + S + B + H ≤ 2C + 2S + rⱼ ≤ 2(C + R).
```

Thus the routing charge is at most twice hindsight, also after summing
independent layouts. The proof works for other prices and nonuniform
charges when the same inequalities and pre-decision information hold.

## Evidence and boundaries

The first four traces have 40 single-slot revisions, 40 equal assignments
and 80 empty frames. Parts expands a bill of materials through 12 tiers of
256 entries with pack rounding. Quorum propagates changes through ten
levels of redundant services and single dependencies. Isolated uses the
same network with one single-dependency failure and 19 isolated pool
failures, each repaired. Image runs four pairs of separable blur passes
and an absolute horizontal difference on 400 pixels. Its nine stages share
three layouts.

| Trace | Direct | Eager | Online | Hindsight | Bought / layouts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Parts | 246,240 | 58,676 | 88,142 | 51,447 | 12 / 12 |
| Quorum | 63,382 | 35,228 | 39,436 | 27,481 | 4 / 10 |
| Isolated | 42,746 | 34,960 | 20,004 | 16,916 | 1 / 10 |
| Image | 416,360 | 47,225 | 60,313 | 40,326 | 3 / 3 |
| Last wave | 1,799 | 1,571 | 3,095 | 1,557 | 1 / 1 |
| Dense | 12,336 | 13,920 | 12,384 | 12,336 | 0 / 1 |
| Hub | 2,056 | 3,608 | 4,112 | 2,056 | 0 / 1 |

The update link visits below exclude building the directory. Each posting
costs a further forward visit, bucket access and append at setup plus the
reserved release. Policy charges include current decisions. The detailed
report includes bucket reads and copies.

| Trace | Direct tests | Online tests + list visits | New buckets / postings | Policy charge |
| --- | ---: | ---: | ---: | ---: |
| Parts | 245,760 | 31,232 + 11,732 | 3,072 / 6,144 | 8,112 |
| Quorum | 63,296 | 25,024 + 174 | 1,024 / 2,944 | 267 |
| Isolated | 42,688 | 16,192 + 104 | 256 / 736 | 158 |
| Image | 416,000 | 13,600 + 17,622 | 1,200 / 3,200 | 7,248 |

Common work sits outside the routing tariff. Setup copies the source, makes
one registry lookup per stage and one insertion per layout, visits every
stage link and evaluates every destination. Each layer retains two integers
per destination. A directory retains N buckets and E references. Each
revision reads submitted edits, multiplies and accumulates every active
contribution, checks touched sums, evaluates changed sums and copies the
final tuple if needed. Temporary maps scale with the affected slots.

For image, common setup is 10,400 links and 3,600 destination evaluations.
Counting link visits alone across setup, index building and all updates
gives 44,822 online versus 426,400 direct. These counts omit bucket accesses.
Updates process 18,227 active links and call 9,020 destination functions.
The no-op-aware full baseline calls 147,600 including setup. All incremental
methods copy 16,400 output slots across 161 snapshots. The code also counts
active links for diagnostics where the algorithm would not need a tally.
Only tallies needed for buying enter the charge. Instrumentation, Python
object sizes, allocation constants and integer bit costs are outside the
model.

**Where it loses.** Eager wins on sustained reuse in three of the first
four traces. Last wave stops on the seventh sparse edit, just as a
256-link directory gets bought. Dense changes bypass buying but still
pay decisions. Hub changes just one parent controlling every link. Its
extra tally reaches the factor of two exactly. A direct formula for
neighbors, an existing index or a vectorized bulk scan can beat either
route. A one-shot consumer may prefer a plain rebuild without any cached
stage totals.

Dropping L from the rule can even violate the bound. On eleven diagonal
links, six single-parent changes leave S = 54 against B = 66. The final
change touches ten parents. Buying because S + d = 66 would cost 173
units in total against 84 direct. Keeping the reserve costs 107.
The executable check reproduces this counterexample.

The ingredients are familiar from ski rental, incremental view maintenance,
reverse dependencies in build systems and sparse gather/scatter traversal.
This exercise combines them with a bound that includes counting and probing.
It makes no novelty claim.
