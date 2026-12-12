# Sparse propagation with a switch to dense replay

Use this on a fixed acyclic graph whose inputs receive successive replacements.
The graph may have repeated edges, shared subexpressions, constants, dead
branches and duplicate outputs. Python 3.10 or later suffices.

```python
from candidate import make

graph = make((8, 3), ((max, (1, 0)), (lambda a: a + 4, (2,))), (3, 2, 0, 3))
assert graph.apply({}) == (12, 8, 8, 12)
assert graph.apply({0: 2}) == (7, 3, 2, 7)
```

Inputs come first, followed by the operations in topological order. Each
operation is a callable and a tuple of earlier indices. Every target is an
index. Pass tuples to `make` and a plain dictionary of input replacements to
`apply`. Each call returns the complete immutable answer in target order.
Use one caller per graph. Values must be exact signed 64-bit Python integers,
strings, bytes or `None`. Booleans are excluded. Callbacks must be pure, total,
deterministic and insensitive to the identity of equal values. The code
assumes valid input and never compares or hashes the callbacks.

## How the switch works

Construction marks ancestors of the targets, evaluates each such operation
once and removes input-independent computations from the update schedule.
The initial empty edit reads the cached answer. Later edits are compared
type first, so bytes and text stay distinct even with Python's `-bb` option.
All changed inputs are installed before evaluating any operation.

Each block of up to 4,096 scheduled operations uses two bit sets per external
source. One marks immediate children and the other marks every descendant
inside the block. A reverse walk computes both, packing them into one integer
so one OR per changed source seeds both schedules. In a single block with
at least 16 inputs, a full replacement that changes every value can reuse
the union for all inputs. Repeated values are still checked.

* Sparse traversal visits the earliest pending operation by taking the
  highest set bit. A changed result schedules its immediate children.
  An unchanged result stops propagation along that path.
* If fewer than eight operations or less than 10% of the block are reachable
  from the actual changes, traversal stays sparse. Otherwise, if at least
  two thirds of reachable operations are already pending, dense replay starts
  immediately. In the remaining cases the first four visits serve as a probe.
  Any unchanged output keeps traversal sparse. Four changes in a row trigger
  replay if work remains.
* Replay takes the reachable suffix from the next pending bit onward, without
  further intermediate comparisons. A contiguous suffix uses a simple loop.
  For gaps, `itertools.compress` selects operations with one byte per bit.
  A late cancellation can therefore cause extra calls.

Every pending parent precedes its children. An unscheduled earlier operation
has no changed parent and keeps its correct value. Thus each visited operation
reads final values, even when edits meet along paths of different lengths.
OR coalesces duplicate visits. The replay suffix contains every possible
remaining change and excludes the finished prefix. Blocks run in the same
order, passing only changed exported values across boundaries. Each scheduled
operation runs at most once per update. No edit dictionaries or frame history
are kept.

## Costs and checks

For a block of size B, individual mask operations can cost O(B) bit work.
Setup scans vertices and edges, paying this additional mask cost per scheduled
operation and parent edge. Stored masks can occupy O(B²) bits per block plus
O(B) bits per incoming source. The cap keeps total space linear in graph size
for a fixed limit, excluding value payloads. Sparse work scales with the edits
and visited operations in one block. Filtered replay scans the block. Larger
graphs also check block boundaries and compare exported values. Rebuilding an
answer costs linear time in the number of targets. Callback and value comparison
costs are additional.

Run `python3 -B -bb check.py` here. It compares full answers with independent
replay, checks saved tuples, tests mixed types and long chains, and counts
calls on interleaved chains. In the 24 chains of length 14, a single changed
lane takes 14 calls, half take 168 and a full change takes 336. These counts
describe work saved. Wall time also includes indexing, scheduling and setup.
Short runs, cheap callbacks, widely shared dependencies and frequent dense
edits can favor straight replay. The thresholds are heuristics.
