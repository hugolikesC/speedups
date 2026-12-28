# When two assembly plans share work

**Verdict — a useful niche optimization.** On a packing report with the
same subassembly at different depths, tracking signed demand cut the source
bytes submitted for counting from 36,864 to 6,144. An optimized competing
method matched that byte count. The difference was in discovery. It used
306 coefficient multiplications against 34 for reverse substitution. On
disjoint plans the extra bookkeeping bought no reduction in source work.

Run `python3 -B independent.py` with Python 3.10 or newer. The units below
count work in one invocation. They give no elapsed speedup.

## Application and contract

A manifest is a byte string of handling categories. Each item marked 1
requires one pad. A bundle combines earlier manifests or subassemblies at
integer quantities. Reports can ask for totals and signed differences
between revisions. They must return a tuple in request order, including
duplicates. A source is counted at most once per request, in original
source order.

The input is already a topologically ordered tuple. Its first S entries
are independent, pure source calculations, here implemented by
`raw.count(1)`. Each remaining entry is a tuple of `(earlier_id, weight)`
pairs. Its value is the sum of the weighted earlier values. No intermediate
rounding, saturation, side effects or hidden reads are allowed. A nonlinear
operation can supply an opaque source, but algebraic substitution cannot
cross it. For example, flooring each of two halves separately gives a
different answer from flooring their sum.

## Competitors and improvement

* **Direct** computes every definition once. **Live** specializes a backward
  output mask to single assignments. Four initial probes cost one credit
  each. Skipping a job refunds four up to eight. Exhaustion replays the
  unexamined prefix in full.
* **Reachable** walks only the requested ancestors, marking each once, then
  evaluates them in source order. This is a stronger alternative to inspecting
  a long suffix for a sparse request.
* **Net** expands each requested bill of materials by level. It nets repeated
  subassemblies within a level before descending and combines all final
  quantities by source before opening any manifest. It shares source values
  between distinct reports. This catches cancellations even for regrouped
  plans.
* **Signed** keeps a sparse vector of coefficients per unfinished node, one
  component per distinct requested answer. Process definitions in reverse
  order. A coefficient c on a definition with child weight w adds c × w to
  that child's coefficient. Remove exact zeros. **Guarded** also permits
  stopping partway and computing the remaining expressions numerically.

Substitution preserves each requested linear expression. Descending IDs
ensure every consumer has already contributed before a node is expanded.
A zero vector therefore proves that no requested answer can observe that
node. In particular, unequal nesting cannot hide cancellation. Separate
components matter because the two requested answers x and −x together
still require x. For arbitrary independent source values, changing any
source with a nonzero component changes some answer. Both algebraic methods
open exactly that support on the checks.

## What transferred

The first six cases use 72 manifests of 512 bytes. Each strategy receives
the same immutable inputs. The table gives source opens and discovery work
for seed 173. The last two columns compare Net with Signed. Source counts,
bytes, products and numeric terms agree across all three rollup seeds.

| Case | Direct | Live | Reachable | Net | Signed | Products, Net / Signed | Peak indexed coefficients, Net / Signed |
|---|---:|---:|---:|---:|---:|---:|---:|
| Subset | 72 | 16 | 16 | 16 | 16 | 16 / 16 | 16 / 16 |
| Repacked | 72 | 72 | 72 | 16 | 16 | 292 / 292 | 80 / 144 |
| Shared | 72 | 72 | 72 | 12 | 12 | 28 / 28 | 16 / 16 |
| Nested | 72 | 72 | 72 | 12 | 12 | 306 / 34 | 84 / 16 |
| Disjoint | 72 | 72 | 72 | 72 | 72 | 84 / 84 | 72 / 72 |
| Wide | 72 | 72 | 72 | 72 | 72 | 1,184 / 1,184 | 1,040 / 1,040 |
| Doubling | 80 | 80 | 80 | 80 | 80 | 158 / 158 | 80 / 80 |

Subset requests two packs and repeats one. Live examined 80 positions and
saved 17 spans. Reachable expanded just two definitions, marked and sorted
18 IDs, and matched the 16 source calls. Repacking mixes shared items into
different groups. Both algebraic methods read 8,192 bytes and Signed
retains more coefficients. Shared cancels the same subassembly at the same
depth. Net handles this just as well.

Nested places the same 60-manifest core at depths one, two and three. The
extra layers also contain real items. Signed cancels the core before
expanding it, examining 28 links and updating 36 coefficient entries. Net
examines 306 links and updates 308 entries. Both sort 12 IDs and finish
with 16 numeric terms. For seed 173 both return `(8, 9, 8)`. Guarded makes
the same substitutions as Signed here, with 31 additional checks.

## Failure cases and costs

Disjoint requires every manifest. Direct uses 84 numeric terms. Signed
adds 84 products and 85 coefficient updates to 72 numeric terms. Wide
requests 16 distinct totals. Signed uses 1,040 numeric terms against
104 for Direct. Guarded chooses Reachable above four distinct requests.

Doubling uses 80 short manifests with zero counts and repeatedly doubles
an earlier total. Direct values stay zero while Signed builds 80-bit
coefficients. Guarded stops after 64 products, with a 33-bit coefficient,
and needs 127 numeric terms. Direct needs 158 terms and no discovery.
The guard stops before expanding an incoming coefficient over 32 bits
or exceeding a total substitution budget of four times the tape length. These
are heuristics. A single large weight can still produce a very wide result.
At a stop, all residual terms remain intact for one shared reachable walk.

The printed counters separate source opens and bytes, retained numeric
values, planning probes and child links, coefficient products and dictionary
updates, numeric multiply-add terms, peak indexed coefficient entries,
coefficient bit lengths, sort keys, saved spans, traversal stack size and
guard checks. Probes mean tape positions for Live and Signed, and expanded
definitions for Reachable and Net. Guarded can do both. Peak entries exclude
the currently popped row and temporary scalars. Sort keys count objects
sent to sorting, with up to logarithmic comparison work per key.

There is no cross-call cache. Constructing the input or obtaining a
topological order is additional work if a caller lacks them. Packing the
Live mask costs one insertion per request plus integer operations scaling
with the highest ID. Algebraic methods deduplicate requests once and gather
answers in original order. With D distinct answers, N definitions including
sources and E links, Signed can perform D × E products and retain D × N
coefficients. Large integer costs grow with bit length. Avoided source calls
must pay for this work. Already stored totals or cheap native counts can
favor direct execution.

The executable compares all six methods against a separate item-by-item
oracle. It also verifies exact source support by propagating basis vectors
forward, checks source order, clears intermediate results and rechecks saved
answers. Seeds 173, 419 and 881 cover the seven families. Two targeted cases
and 320 small random programs add duplicate requests, opposite signs, zero
weights and a nonzero 80-bit fallback result. Oracle work and instrumentation
are excluded from the method counts.

Backward liveness analysis, bill-of-materials netting and reverse accumulation
for linear maps are established techniques. The comparison makes no novelty
claim.
