# Replaying ordered work after edits

A repeated command span can have the same effect even when it starts at a
different offset and the machine's full state has changed. Search for an
exact span, run any intervening commands, then validate only the entry values
that the earlier execution actually used. This can skip an entire sequence of
branching, noncommuting operations without computing a general transfer function.

## Contract

`Replay(step).run(initial, commands, Counter())` returns the tuple of all
emissions in order and the entire final state as a tuple. `direct` calls the
same step once per command. Each run starts from the supplied immutable tuple
of integers. Commands are a tuple of integers. Fix the slot schema and step
for the cache lifetime. A step takes a port and one command and returns one
immutable value. Bound integer widths and output size, including referenced
objects. Results have value semantics.

Steps must be total, deterministic and sequential. Their only interaction
with mutable state is `port.read(i)` and `port.write(i, value)`, with plain
integer indices from zero through the state length minus one. Negative
indices would alias other keys. No external effects, identity tests, hidden
inputs, retained ports or observers of intermediate writes. A cursor that
matters must be an explicit slot or part of the commands. No associativity,
commutativity, idempotence or future version is assumed.

## Discovery, execution and proof

* With an empty table, trace up to C consecutive blocks of B commands.
  Subsequently search up to B possible starts from the current cursor. The
  first, middle and last command select one record. Verify the entire ordered
  B-tuple, including duplicates. Stop searching after four failed full tests.
* Execute any gap in order **before** checking the record. On a match, check
  every recorded input slot against the current state. If valid, apply all
  final writes and append every cached emission. Otherwise execute and trace
  that span. If no span matched, trace B commands at the original cursor.
* During tracing, save each slot's first read before any local write. Also
  retain its last write, even if that write originally left the value
  unchanged. Discard oversize traces, keeping their actual outputs and effects.
  Replace a record with the same anchor, otherwise evict the oldest insertion
  at capacity. Four consecutive misses on a warm run send the remainder
  directly through the step function. Four initial overflows do the same.
  Partial tails always run directly.

For a validated span, consider the first read that could differ. A local
write preceding it would be identical by determinism up to that point.
Without such a write the input guard checks its value. Thus no read can
differ, including those selecting branches and further slot indices. All
emissions and final writes agree. Slots never written keep their current
values. Induction over direct gaps and replayed spans proves equality of
the entire response. Sampled anchors affect opportunities only.

For example, a span `write(0, 0)` starting at zero has no net change. Saving
only changes would wrongly leave seven in that slot on replay from seven.
Similarly, a leading insertion of seven before a cached running sum changes
the required carry. Checking before executing the inserted command would
accept the wrong result.

## Evidence

Run `python3 -B experiment.py` and `python3 -B check.py` here with Python
3.10+. The demonstration checks every output and final slot against direct
execution. Each row below includes the first fill and seven more calls.
Positive cases start with 1,024 commands and successively duplicate one
command, remove two or reverse five. Orders try a primary bin then a backup.
A vector editor moves independent layer pens and finds the nearest snap
guide. A formatter expands tabs and resets the column at line breaks.

| Step invocations | Direct | Fixed starts | Whole state | Seeking with read guards | Blocks reused |
|---|---:|---:|---:|---:|---:|
| Orders | 8,186 | 4,410 | 5,082 | 1,530 | 208 |
| Vector editor | 8,186 | 4,410 | 2,970 | 1,530 | 208 |
| Columns | 8,186 | 4,410 | 1,562 | 1,562 | 207 |
| Changed running carry | 8,192 | 8,192 | 8,192 | 8,192 | 0 |
| Disjoint commands | 8,192 | 8,192 | 8,192 | 8,192 | 0 |
| Matching anchors with distinct interiors | 8,192 | 8,192 | 8,192 | 8,192 | 0 |

`aligned` disables the offset search. `whole` keeps the search but checks and
restores every slot, storing 2S pairs for S slots. `seek` uses both shortcuts.
The printed `cold` row is the first call **included** in `seek`. The vector
editor checks 16 guides per step, so the search and guards leave 24,480 of
130,976 distance evaluations. Columns save no further callbacks over whole
state. The negative cases incur overhead with zero avoided callbacks.

## Accounting and limits

With B = 32, C = 64 and pair budget D = 32, at most 64 records survive.
Each retains a triple, 32 commands, 32 outputs and at most 32 combined
input/write pairs. Tracing and testing need O(B+D) scratch over the live
state and output. The table takes O(C(B+D)) space, independent of history.
The caller owns the diagnostic counters. The whole-state control instead
uses O(C(B+S)) space.

The printed counts describe logical work, without assigning equal cost to
unlike operations.

* All methods initialize and freeze `state` slots and build and freeze
  `items` output positions. `reads` and `writes` are actual callback accesses.
  `steps = gap + tail + B × (store + overflow)` for replay. Each traced or
  whole-state attempt also constructs B reply positions before extending
  the full output. Each hit extends it by B cached positions.
* `seeded + probes` triples are built. Each probe looks up one triple.
  `tests` counts full tuple equality attempts, at most B token comparisons
  each. Charge B × (`tests + slices`) token positions for candidate and
  new-span slices. At most four candidate slices per search bound repeated
  anchor costs. `stale` counts exact spans with a failed state check.
* `traced` counts accesses through the tracking wrapper, including any
  after overflow. `guards + patches` counts pairs materialized for storage.
  Each `store` performs a membership test and assignment. `replace` and
  `evict` count discarded records. `checked` and `restored` count actual
  validation reads and replay writes. Dictionary costs assume average
  constant-time operations. Collisions can increase lookup work.

For example, vector replay pays for 32 initial anchors, 683 search probes,
210 full tests, 38 other slices, 5,548 tracked accesses, 457 guard checks,
627 replay writes and 39 stores containing 201 pairs, including two record
replacements. Its 6,656 avoided callbacks must collectively cost more than
this extra discovery, tracing, block buffering, storage and control work
to break even. Cheap steps may lose despite very high reuse. Long unique
prefixes can trigger bypass before a reusable suffix. A changed live carry
can invalidate every subsequent span. No elapsed-time gain is inferred.

## Prior work

The ingredients are familiar from memoization, dynamic dependency tracking
in self-adjusting computation and incremental builds, write logs, and
offset-independent block matching in file synchronization. This experiment
combines bounded search with dynamic entry checks and ordered replay. It
does not establish novelty.
