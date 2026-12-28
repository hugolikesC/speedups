# Which decisions can a changing map reuse?

**Verdict — a useful niche for incremental computation.** The interval index
correctly skipped work on a new application. On a slow sweep it performed
48 of 6,144 possible profile evaluations after setup. Large jumps forced all
6,144 and added bookkeeping. A static dispatch table matched its choices on
this workload. A separate, general stage wrapper helped when earlier
decisions recurred. These comparisons count work, with no elapsed-speed claim.

## Reproduce

Run `python3 -B independent.py --detail` with Python 3.10 or newer. The
standalone path contains an independent direct implementation, two
application-specific controls and the reusable wrapper. To include the
reviewed pipeline, place its inspected source alongside this script as
`experiment.py` and run the following command.

```sh
python3 -B independent.py --target ./experiment.py --detail
```

The optional flag imports that Python file. The default run requires only
the standard library. Omit `--detail` for a short table. Detailed counters
separate construction from subsequent work and include the pipeline's live
edge and heap-entry counts at both boundaries.

## What changed

The model is a map preview of shorelines across 128 terrain profiles.
Each profile has 65 synthetic samples at six-bit elevations. A common,
signed integer water level produces a local band by floor division after
subtracting a profile's datum. Band width is 128. A crossing is an adjacent
pair with precisely one elevation at or below the band. The scanner inspects
all 64 segments, retaining a single count. Every stage observes the water
level through one bucket read.

Each case starts cold and has 48 edits. All 49 raw water levels in each case
are distinct. Four edits request no outputs. The other 45 frames each
request the source, all profile counts in reverse order and two extra copies
of one count. Every method supplies 5,895 integers. The checker compares
every intermediate channel, even on empty requests, and rechecks saved
tuples after discarding the engine.

* **Slow** spreads the 128 datums across all residues and moves one unit
  at a time.
* **Scrub** crosses one boundary in alternating directions with increasing
  excursion. Sixteen profiles straddle it. The other 112 remain stable.
* **Coarse** moves one full band per edit. Every profile enters a new band.
* **Shift** starts with three new bands and then alternates between two,
  with a smaller drift inside each band.

## Complete segment counts

Every entry includes the initial 8,192 segments. The same profile generation
and verification harness runs outside these counts.

| Input | Direct | Interval index | Static calendar | Index with two traces | Calendar with two traces | Calendar with level tables |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Slow | 401,408 | 11,264 | 11,264 | 11,264 | 11,264 | 8,192 |
| Scrub | 401,408 | 57,344 | 57,344 | 9,216 | 9,216 | 8,192 |
| Coarse | 401,408 | 401,408 | 401,408 | 401,408 | 401,408 | 8,192 |
| Shift | 401,408 | 401,408 | 401,408 | 81,920 | 81,920 | 8,192 |

The direct loop computes the band and scans the profile without any dependency
machinery. The calendar groups profile IDs by datum modulo 128, inserting
128 IDs at setup. From old level x to new level y, wake the residues of integers
in the half-open traversal `(min(x,y), max(x,y)]`. The calendar tests either
those integers or the occupied residues, whichever list is shorter.
A jump of at least one width touches everything without a residue test. The
calendar made 48, 96, zero and 1,472 update probes in table order, plus
48, 768, 6,144 and 6,144 profile dispatches respectively.
This shortcut relies on a fixed common width and known datums. The pipeline
has to discover dependencies through callbacks.

The level-table control exploits additional structure. Each adjacent pair
contributes one crossing from its lower elevation up to, but excluding, its
higher elevation. Increment a difference array at the lower end, decrement
at the higher end, then take cumulative sums. Setup visits all segments once,
performs 16,384 signed updates and 8,064 prefix additions and retains 8,192
count slots. It still looks up 176, 896, 6,272 and 6,272 answers respectively,
including initialization. Fewer segment visits alone cannot rank these methods.

## Costs of discovering changes

The reviewed index started with 129 channels, 128 calls and reads, 128
subscriptions and 256 endpoints, including 252 heap pushes and four
heapified entries. Each update stream has 48 source checks. The linear
interval tester inspects 6,144 subscriptions in each stream and schedules
the same stages as the continuous index here.

| Updates only | Index visits | Endpoint pushes / pops | Edge checks | Queue jobs | Rebuilt entries |
| --- | ---: | ---: | ---: | ---: | ---: |
| Slow | 96 | 96 / 48 | 96 | 48 | 0 |
| Scrub | 826 | 1,536 / 778 | 1,536 | 768 | 508 |
| Coarse | 6,636 | 12,288 / 6,636 | 12,288 | 6,144 | 5,334 |
| Shift | 6,681 | 12,288 / 6,636 | 12,288 | 6,144 | 5,334 |

A visit can be just a stopping heap root. Each queued job incurs a separate
push and pop. Every scheduled profile here drops and adds one edge. On scrub,
only 384 of the 768 calls changed their answer. Crossing a bucket boundary
guarantees a changed observation, while the final count can stay equal.
Coarse had 492 stale endpoint pops. The adaptive mode reduced its update
visits to 1,024 but did all 6,144 scans and rebuilt subscriptions for 387
channels in total. The fused loop avoids this maintenance.
On slow and scrub, indexing can pay when avoided subscription tests outweigh
endpoint operations, construction, stale cleanup and extra memory.

## A general improvement for repeated decisions

The wrapper uses only the public `get`, `ge` and `bucket` observations. For an
existing list of pure integer stages, build one wrapper per stage and graph.

```python
from collections import Counter
from independent import TwoBack
from experiment import Pipeline

work = Counter()
wrapped = [TwoBack(stage, work) for stage in stages]
graph = Pipeline(initial, wrapped, mode="indexed")
```

When a stage wakes, its last observed decision often just became invalid.
The decision from two actual calls ago can still match, even though the raw
source has never repeated.

Record the methods, arguments, returned observations and answer. On a later
call, try that older trace against the live reader. Determinism forces each
next operation and its arguments as long as all previous replies match.
A complete match permits returning the stored integer. At the first mismatch,
the differing read itself is still required. Run the stage through a proxy
that supplies the matched prefix and the **current** differing result, then
records fresh reads. This preserves exactly one real observation in each
original position, including duplicate reads. The pipeline still refreshes
all subscriptions, even if the output stays equal. The tests compare the
underlying pipeline counters with and without wrapping.

Each wrapper keeps up to two completed traces of eight observations apiece.
A ninth observation disables it. Two consecutive failed probes clear the
traces and bypass capture for four actual stage calls. Repeated failures
extend that pause to 16 and then 64 calls. A hit resets it. These fixed
limits are heuristics, with no lookahead.

On scrub, 128 wrappers saved 128 initial observations and 16 more on first
crossings. The next 752 probes hit. This removed 48,128 of 49,152 update
segment visits while preserving all 768 underlying update reads. On slow,
176 records bought no hits. On coarse the wrappers added 768 failed probes
and saved no body calls. On shift they recovered after the first pause and
reused 4,992 results. The detailed ledger counts recorded observations,
copied prefix records, probes, failed probes, proxy replies and bypasses.
A hit must save more work in the stage body than the proxy, argument
recording, matching, retention and failed probes cost.
Cheap formulas, long traces, nonrepeating or longer cycles can lose.

The same condition can occur in layout at a line-wrap threshold and in a
schedule that switches between two shift patterns. Only the map transfer
is counted here. Determinism, immutable constants and unobservable callback
calls are essential. A callback inspecting reader identity or depending on
untracked state would invalidate the proof. The approach combines familiar
dynamic dependency tracking, event calendars, difference arrays and bounded
memoization. It makes no novelty claim.
