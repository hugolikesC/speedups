# How much can old evidence save?

`analyzer.py` counts callbacks and data accesses under three replay policies. It runs the real calculation once per reached question in each frame. It models both reuse policies from those observations and earlier evidence. These counts cannot predict elapsed time or establish an absolute lower bound.

Use Python 3.10+ and run `python3 -B -bb check.py` in this directory. No packages or data files are required.

```python
from analyzer import analyze

def lookup(q, read, ask):
    return read(1) if read(0) else None

states = ["x", b"x"] * 3
frames = [({1: x}, (0, 0)) for x in states]
sample = ((1, None), 1, lookup, frames)
counts = analyze(sample, expected=[(x, x) for x in states])
assert counts["complete"] == 1
assert counts["direct_calls"] == counts["last_calls"] == 6
assert counts["history_calls"] == 2
```

A string and bytes alternate, so the latest trace always misses. History saves four callbacks but uses ten verification reads plus four reads in executed bodies. Direct evaluation needs just twelve reads.

Use `analyze(sample)` for counts alone. With an independent validator, use `analyze(sample, expected=validate_workload(sample))`. Expected replies are a list of ordered tuples. An incorrect frame count, tuple shape, value, type or position raises `ValueError`. Expected values never guide replay.

## What each policy knows

A sample is `(initial, count, compute, frames)`. Apply each frame's edits before serving its requests, including repeats. The pure deterministic `compute(q, read, ask)` can observe changing data only by reading input slots or asking lower-numbered questions. The active depth limit is 24. Values are exact integers excluding booleans, strings, bytes or `None`. Equality requires matching types.

Every policy shares one fresh answer memo across requests, verification and recalculation within a frame.

* **Direct** runs every newly reached question.
* **Last** retains the latest trace per question across gaps in demand.
* **History** keeps all distinct traces per question in a prefix tree. Each fork selects a continuation by observed type and value.

A trace records the first use of each direct input and child question in order. Child answers are verified recursively. If a child reruns but returns an equal answer, its parent may still match. A miss pays for probes through the first difference and then executes the whole body. Repeated accesses in a body count in full. A question with no observations misses once and can subsequently match without probes.

## Why one pass suffices

For a fixed question, the ordered answers so far determine the next distinct operation or termination. Every checked prefix is on the current live path. A hit verifies all direct children. A miss reaches all those children in the body, possibly after checking a prefix. Given the shared memo, all policies therefore reach the same set of questions.

The analyzer counts checks against earlier evidence before inserting the fresh trace. It compares every matching terminal answer with the fresh result. Each step remembers its last branch. Once the current path diverges, older marks elsewhere cannot restore a Last hit. The independent test in `check.py` filters lists of complete prior paths online and actually invokes the callback on misses.

## The flat integer result

| Suffix for `direct`, `last` and `history` | Meaning |
| --- | --- |
| `_calls`, `_hits` | Body executions and executions avoided by evidence. Their sum equals `direct_calls`. |
| `_compute_reads`, `_compute_asks` | Raw accessor calls in executed bodies, including repeats. |
| `_verify_reads`, `_verify_asks` | Input and child probes while checking evidence. |
| `_memo_hits` | Repeated frame lookups from roots, bodies and checks. |

`frames`, `questions` and `requests` give the frame count, declared question count and total requested positions. `observations` sums the distinct direct accesses per reached question and frame. `history_extra_hits` equals `last_calls - history_calls`.

One logical reference means one observed scalar per edge or one answer per terminal. Separate edges holding equal values count separately. The two storage models share one physical tree in the analyzer.

* `last_traces` and `last_refs` are final counts. `last_peak_refs` is the maximum after any question completes.
* `history_traces` counts terminal paths and `history_edges` counts distinct prefix extensions. Their sum is `history_refs`. `history_unshared_refs` counts the same paths stored separately.
* `history_payload_charge` counts one byte per stored byte and four per stored string character, charging repeated logical references separately.

## Limits and controls

Each policy probes at most the live trace length per question. A fork uses a dictionary to avoid scanning all prior paths. Default limits of `max_refs=1_000_000` and `max_payload=64 << 20` bound admitted references and payload charge. Python metadata, current inputs, frame memo and active traces cost additional memory.

**Require `complete == 1` for the unlimited comparison.** If a suffix would exceed a limit, the analyzer skips its entire insertion, preserves prior history and clears the latest trace for that question. All ordered replies still come from fresh evaluation. Both replay totals then describe this capped policy. `ref_skips` and `payload_skips` count rejected insertions, checking references first. Raise the limits and rerun if resources permit.

Two 200-frame controls show the range. Twelve four-level chains cycling through five states need 9,600 direct or Last callbacks and 240 with History. Changing only the final one of 32 inputs to a new value each frame needs 200 callbacks under every policy. Each replay adds 6,368 verification reads in that case.
