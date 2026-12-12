# Updating a calculation graph after an edit

Use one evaluator for a fixed directed acyclic graph. It keeps the latest
values, groups independent computations by level and stops a path when its
output stays equal. It returns the complete ordered target tuple each time.

```python
from candidate import make

nodes = ((max, (1, 0)), (lambda a: a + 4, (2,)))
graph = make((8, 3), nodes, (3, 2, 0, 3))
before = graph.apply({})
assert graph.apply({0: 2}) == (7, 3, 2, 7)
assert graph.apply({}) == (7, 3, 2, 7)
assert before == (12, 8, 8, 12)
```

## Input contract

Use Python 3.10+ and the standard library. Pass tuples for the initial
values, nodes and targets. Inputs have indices starting at zero. Each
subsequent node is a pair of a callable and a tuple of earlier indices,
in argument order. Repeated parents and targets are legal. Targets can
include inputs or be empty. Call `apply({})` first, then pass a plain
dictionary of input replacements for each edit. Finish one call at a time.

Values are exact built-in signed 64-bit integers, strings, bytes or `None`.
Booleans are excluded. Callbacks must be pure, deterministic and total on
valid data. Equal values of the same type must be interchangeable regardless
of identity. These are caller guarantees. Rebuild the evaluator when the
graph, functions or targets change.

## How propagation works

A reverse pass marks the ancestors of the targets and counts uses. Setup
evaluates each live computation once, including constants. Static subgraphs
stay out of the queues. A unary operation can follow its computed parent
directly when it is the only live consumer. Each step of this chain still
compares its own result and preserves any intermediate target.

Treat each such chain as one job. Inputs are at level zero. The level of a
job is one more than the greatest level of its input-dependent parents.
Consequently every job has a parent in the immediately preceding level.

* For sparse changes, insert the affected job indices into sets by level.
  Edges that skip levels go straight to their destination sets. All edits
  are installed before any job runs. At each level every parent is final,
  and multiple notifications of the same job collapse into one.
* If every job in a level runs, defer notifications to the next level.
  When every final result changes, the entire next level must run. This
  also applies when every input changes. Edges that skip levels are still
  handled explicitly.
* At the first unchanged result, send the deferred notifications for the
  changed prefix and resume sparse notification for the rest of that
  level. No callback is repeated. A stable step inside a chain ends the
  chain, even if an earlier target within it has changed.

By induction on levels, a live callback after setup runs exactly once if
any of its direct parent values changed and otherwise stays idle. Comparisons
check types before equality, including under `-bb`. The previous answer can
be reused until a target changes. No edits or past frames are stored.

## Cost and limits

Setup and graph storage are linear in vertices, parent references and target
positions, plus the initial callback work and the current values. An empty
edit is constant time. Other edits pay for input replacements, levels
visited, scheduling, evaluated callbacks and their arguments, value comparisons
and gathering the targets if any change. A long edge can cause a scan across
empty levels. Comparing large equal strings or byte sequences also costs time.
When most cheap computations change, a tight full replay can be faster.

## Check

Run `python3 -B -bb check.py` in this directory. The independent reference
recomputes the full graph. Instrumented cases also verify exactly which
callbacks ran, including a cutoff partway through a full level, long edges,
static branches and a join where changes cancel.

The check includes 64 independent chains of 12 increments each. Over 32
frames, including setup, changing one input per edit requires **1,140
callback invocations** versus **24,576** for full replay. Changing every
input on every edit requires **24,576** in both methods. These are checked
operation counts. Elapsed time also depends on scheduling and callback cost.
