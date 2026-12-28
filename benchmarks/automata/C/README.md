# Byte edits and finite-state work

Run `python3 -B -bb check.py` with Python 3.10+ and the standard library. Both diagnostics return flat dictionaries of nonnegative integers. They use valid inputs and keep no state between calls.

A sample is `(initial, transitions, costs, edits)`. Both tables have one row per state (1 to 16 states) and one column per byte value. Entries give the next state and a signed 32-bit cost. Each edit `(start, stop, data)` replaces the current half-open byte range. Starting at state zero with score zero, a byte adds its cost in the current state and then changes the state. Each answer is the final state and total score.

## A reset can preserve the tail but change the score

This example uses the whole-document control and callback builder from the checks.

```python
from analysis import account, describe
from check import CachedStep, callbacks

# A zero byte resets the state and charges a state-dependent cost.
t = tuple(tuple(0 if b == 0 else s ^ (b & 1) for b in range(256))
          for s in range(2))
c = tuple((charge,) + (0,) * 255 for charge in (1, -2))
sample = (b"\x01\0zz", t, c, [(0, 1, b"\x02")])
shape = describe(sample)
assert shape["whole_rescan_bytes"] == shape["prefix_replay_bytes"] == 8
assert shape["reset_replay_bytes"] == 6
assert shape["core_replay_bytes"] == 5
counts = account(CachedStep, sample, *callbacks(t, c))
assert counts["setup_stepped_bytes"] == counts["edit_stepped_bytes"] == 4
assert counts["step_calls"] == 2 and counts["byte_state_upper_bound"] == 8
```

The answers are `(0, -2)` and `(0, 1)`. Both documents contain the same zero byte. It leads to state zero from either incoming state, yet its charge differs. Replaying the second document through that byte makes the old contribution of the two trailing bytes reusable.

## Stream structure

`describe(sample)` reads the tables and edits without scanning the document through the machine. It follows table edges from state zero over all 256 symbols to classify reachable states. `transition_columns` and `joint_columns` count distinct mappings of source states to destinations and to destination-cost pairs, respectively. Permutations, resets to a single state and resets with a uniform cost use all declared states. `reachable_reset_symbols` and `max_abs_reachable_cost` restrict sources to the reachable set.

Raw edit kinds partition the edits into empty edits, insertions, deletions and replacements with two nonempty spans. No-ops include identical rewrites. `shifted_suffix_bytes` counts outside bytes whose offsets change during a resize. Gaps compare the previous output range to the next input range in shared coordinates. Overlap and boundary contact both give a zero gap and count as touching.

For each pair of documents, keep the longest equal prefix, then the longest equal suffix disjoint from that prefix in both documents. Repeated bytes may extend the prefix past the edited range. `changed_old_bytes` and `changed_new_bytes` count the two residual spans. Each work model below includes the initial length.

| Count | Strategy for each update |
| --- | --- |
| `whole_rescan_bytes` | Walk the entire updated document from state zero, including after no-ops. |
| `prefix_replay_bytes` | Resume from the saved state and score at the common prefix boundary. |
| `reset_replay_bytes` | Resume at the prefix and stop just after the first reachable reset in the common suffix, or at the end if none occurs. With one reachable state, skip the whole suffix. |
| `core_replay_bytes` | Walk only the new residual span, assuming an available suffix summary valid for its incoming state. |

After a reset, the old and new paths have the same state. Add the old final score minus the old score at the join and reuse the old final state. This rule may miss earlier agreement and convergence over several symbols. `suffix_saved_bytes` counts savings relative to prefix replay. `whole_scan_byte_state_upper_bound` charges one complete walk per declared state for each document. These models exclude comparisons, reset searches, checkpoint storage, summary construction and maintenance.

The implementation keeps a bytearray and compares views of the old and inserted bytes using binary search on each matching edge. Probes cover only the undecided range, giving linear worst-case comparison work. A translation table locates resets in blocks of 4,096 bytes. For `n` states and peak length `L`, extra space is O(256n + L). Work is O(256n + initial length + sum of old and new lengths + edit count) in the worst case. Repeated front insertions can cause quadratic total copying.

## Callback accounting

`account(make, sample, scan, merge, step)` passes fresh unhashable proxies to `make(initial, scan, merge, step, states)`. It calls `value()` once and `replace` once per edit, retaining every answer through engine release. Supply callbacks for the sample's tables. `step(data, state)` returns a state and score starting from that state with zero score. `scan(data)` returns those pairs for all starting states in order. `merge(left, right)` composes two such summaries in document order. There are no extra verification calls.

Unprefixed counts cover the entire run. `make_`, `value_`, `edit_` and `release_` isolate construction, first answer, all edits and immediate teardown. `setup_` combines the first two. Each scope counts calls, bytes, empty scans and steps, largest inputs and two logical quantities.

* `byte_state_upper_bound = states * scanned_bytes + stepped_bytes` charges separate walks from every state for a scan and one walk for a step.
* `merge_rows = states * merge_calls` counts requested composition rows separately.

`peak_edit_` fields take maxima over single edits. Internal calls within the original callbacks and independent engine work are invisible. The counts give neither elapsed time nor a correctness guarantee. Accounting adds constant work per callback and edit, plus one retained answer reference per reply.

`wrappers_released` reports how many of the three proxy weak references have cleared. Interpret `engine_released` only when `engine_weakref_supported` is one. Both observations are immediate. Deferred reclamation or external references can keep objects alive. Proxy clearance alone cannot establish engine release.
