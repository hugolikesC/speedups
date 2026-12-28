# A discarded cursor can make an exact lookup more expensive

**This is a niche optimization.** The retained-step quota bounds discovery callbacks
and stack size. It preserved all requested values in this transfer. On an
editor trace it cut execution from 128 calls to 15, yet raised payload work
from 173 to 270 accesses. Keeping one additional operation cut work to 61.
A simple whole-log baseline matched or beat the guarded panels on payload
in every case here, with a higher worst-case stack cost.

## Transfer and independent control

A document has an immutable, strictly increasing table of line starts from
zero through a terminal sentinel. An editor log sets an integer cursor line
and resolves valid text offsets into (line, column) pairs in other slots.
A resolver checks both boundaries of the cursor line when present. On a
miss or absent cursor it performs exact binary search. The returned pair
is independent of the hint. Only the final projection is observable.

The straight replay and the independent backward control use the same
operations. The control tracks outstanding destinations in a set, removes
each on its last definition and adds the cursor for a retained lookup
(`reads`). It has no panels, bit masks or quota. The `values` variant
ignores the cursor dependency. A separate `bisect_right` oracle ignores
all hints and checks entire ordered replies, including duplicate slots.

The main trace supplies 113 successive scroll positions followed by 15
annotation offsets on the last line visited. The cursor starts absent.
Changing the document length leaves the log shape and displayed text
region fixed. The distant control moves the offsets one line away.

## What the bound leaves open

Count one payload access per state read, state write or line-table entry
inspected. Each move costs one. A local lookup with a hint costs four.
On a document of 2^p lines a lookup without a hint costs p+2. A legal
value-only mask removes all cursor setters. Direct replay costs 113+15×4
= 173. The sliced payload costs 15(p+2), exceeding direct for p ≥ 10.
Their ratio has no constant upper bound as the existing index grows.
The reviewed callback inequality still held in every test.

**Improvement.** Require agreement on the inputs selected by `before`
to imply both the same demanded post-state and the same nonnegative
payload count for a retained operation. `GuardedLocate` adds the cursor
bit with one OR. It uses the same resolver, no additional setup pass or
per-command storage. The original conservative all-reads rule already
suffices here. This extra contract matters when minimizing dependencies.

Starting from agreement on the residual prefix demand, a skipped command
leaves required slots intact and saves nonnegative work. Each retained
command preserves agreement on the next demand and incurs its direct
payload cost. A directly executed prefix starts from a matching panel
boundary. Induction bounds guarded payload by direct payload. Discovery,
allocation, hidden runtime effects and elapsed time are outside the proof.

## Results

Entries are **executed calls / payload accesses**. Panels use the reviewed
defaults with value-only masks. Guard uses the same code with the stronger
input mask. Reads is the independent whole-log control.

| Case | Direct | Panels | Guard | Reads |
|---|---:|---:|---:|---:|
| 256 lines | 128 / 173 | 15 / 150 | 16 / 61 | 16 / 61 |
| 4,096 lines | 128 / 173 | 15 / 210 | 16 / 61 | 16 / 61 |
| 65,536 lines | 128 / 173 | 15 / 270 | 16 / 61 | 16 / 61 |
| Distant offsets | 128 / 353 | 15 / 210 | 16 / 241 | 16 / 241 |
| 16 annotations | 128 / 176 | 16 / 224 | 128 / 176 | 17 / 65 |
| Four scroll bursts | 512 / 692 | 63 / 423 | 64 / 244 | 16 / 61 |
| All 16 commands needed | 16 / 61 | 16 / 61 | 16 / 61 | 16 / 61 |

The last four cases use 4,096 lines. For 16 annotations the guard exhausts
the 16-entry quota before finding the cursor, forcing the entire prefix.
Across four bursts each panel preserves intermediate results overwritten
in the next. Whole-log analysis stops after the last burst's 16 useful
steps. Distant offsets make the preserved hint a wasted check.

## Overhead and replay

* All modes receive the same logical log and index. Generating them costs
  N commands and 2^p interval additions plus 2^p+1 index entries. A cold
  index build can dominate the replay comparison. Each path copies the
  state and projects the reply once (16 and 17 slots on the main trace).
  There is no persistent cache or maintenance between calls.
* Direct has zero discovery visits. In the table each panel probe retains
  a command, so probes and input-mask updates each equal the displayed
  panel calls, except **guard on 16 annotations** (16 each) and **both
  dense runs** (2 each). Each retained command adds a push and replay.
  Each invocation builds full and requested masks, with one bit insertion
  per requested position, plus one stack per panel. Peak stack is at most
  16 here. Reads visits and stacks exactly its displayed calls here, with
  one membership test and removal per visit plus an insertion per lookup.
  It builds a request set and can stack the whole log in the worst case.
* Guarding local lookups saves 112 payload accesses against 16 probes,
  16 mask updates and stack handling. Use direct execution on known dense
  plans. Prefer whole-log analysis when a recent suffix defines all final
  values and stack capacity permits. These counts imply no runtime ratio.

Run `python3 -B independent.py` for standalone controls. Add the reviewed
source directory as the sole argument to include both panel variants.
Seven traces check saved replies after subsequent executions. For each
mask rule, 256 four-command logs × four projections × three panel settings
give 3,072 further panel comparisons. All 6,144 passed, including empty
and repeated projections. The checks cover this typed editor model.
