# When queued Boolean edits are worth combining

**This is a niche optimization.** A short, repeatedly observed list of assembly
kits benefits when a shared tool changes availability. The automatic method
started 2,138 gates against 7,163 for forward packing and 8,078 for a lazy
scalar competitor. Rotating the observed kit reversed the comparison with
scalar replay. The direction of the dependency traversal matters as much
as packing the edits. These counts do not establish elapsed-time gains.

## Contract and competitors

Each `Engine.run` gets 0 to 32 already queued edits. Assign one integer bit
to an input, return its old bit and every requested post-edit node bit in
the specified order, including duplicates. At return **all** input and
gate bits must be current. Earlier immutable replies survive later calls.
The graph is fixed, binary, topologically numbered, and uses bitwise AND,
OR and XOR. There is no feedback or side effect within a queue. The demo
uses shallow graphs because demand evaluation is recursive.

* **Scalar** resolves only observed ancestors, short-circuits controlling
  values, caches until an effective change, and uses the entering state
  whenever all edits cancel. It settles only net changes at return, reusing
  the last valid cache. This challenges the need to propagate every edit.
* **Dense** uses one bit per successive state and a straight topological
  sweep with no scheduler or successor lists.
* **Forward** reimplements the earlier packed propagation core with a
  dictionary of changed words. It schedules successors only if some lane
  differs from the entering bit. The earlier preselection rule is disabled
  to isolate the core. All packed modes skip gate work for all-no-op queues.
* **Pull** builds histories only for watched nodes and their required
  ancestors. Then it propagates net input changes in topological order,
  reusing cached final lanes. Temporary changes outside the observed
  dependencies never need propagation. The same split applies to short
  lists of validation rules, pixel hit tests and destination queries.
* **Auto** limits speculative demand work and falls back to forward packing.
  It makes no prediction about scalar or dense runtime.

An effective flip at index j XORs the suffix mask 2^k − 2^j into that
input's k-bit history. The last lane supplies its current value during
replay. Bitwise evaluation gives the exact history by induction. A branch
can be skipped only if the controlling operand settles the result for
every lane. The final pass schedules a gate whenever a parent has a net
change, even if its other parent had a temporary pulse.

## Bound and counterexamples

Let F count forward gate starts. Let J be the gates scheduled to settle
net changes and H the gates resolved for demanded histories. Every
net change happened in at least one lane, so J is a subset of the forward
schedule. Pull starts exactly |H ∪ J| gates, at most the graph's gate count.
Its successor visits are a subset of forward's. H can nevertheless include
a large region that forward never touches.

Count C outgoing references of inputs that changed during the queue and
returned to their initial bit. Forward visits those references. Since each
gate has two inputs, C ≤ 2F. Auto attempts demand only if the number W of
watched bits is at most C and at most half of those watches are distinct.
It charges at entry, before descent, and permits at most floor(C/2) gate
starts. If exhausted, it removes computed gate words, keeps the source
histories and runs forward. No speculative output has escaped.

**Auto starts at most 2F gates**, including aborted work. On success the
count is at most |J| + floor(C/2), and on abort it is at most F + floor(C/2).
The bound is tight. Two gates with duplicate inputs receive four cancelled
references. Watching an unrelated three-gate chain exhausts the two-start
budget and forces both forward starts, giving 4 against 2. Even success
can lose. Four gates sharing both a cancelled and a persistently changed
input must all settle. Two unrelated demanded gates give 6 against 4.
Both examples are executable checks. The bound excludes discovery,
dictionary operations, stack traffic and output decoding.

## Deterministic evidence

Run `python3 -B independent.py` with Python 3.10 or later. Seeds 17, 101
and 1009 each give eight blocks of 32 edits per family. Each row covers
768 receipts plus W watched positions. Columns count gate starts including
short circuits and abandoned partial work. The last column counts automatic
demand completions and aborts out of 24 blocks.

| Family | W | Scalar | Dense | Forward | Pull | Auto | Completed / aborted |
|---|---:|---:|---:|---:|---:|---:|---:|
| shortlist | 2304 | 8078 | 15360 | 7163 | 2155 | 2138 | 18 / 0 |
| rotate | 768 | 4738 | 15360 | 7163 | 4737 | 7163 | 0 / 0 |
| hidden | 6144 | 18471 | 15360 | 567 | 8071 | 567 | 0 / 0 |
| all | 98304 | 321796 | 15360 | 7163 | 13179 | 7163 | 0 / 0 |
| unrelated | 768 | 196224 | 13032 | 768 | 12264 | 1152 | 0 / 24 |

Each of 128 kits requires a common tool, a specific part, and one part from
each of two substitute pairs. The same edits drive a four-kit shortlist,
one rotating watch, and complete catalog observation. With the tool absent,
hidden-field updates stop at the first gate. The unrelated family changes
32 panel gates while observing a static 512-input parity tree. Unbounded
pull starts 12,264 gates there. The cap cuts this to 1,152 including all
24 failed attempts. Forward alone needs 768.

### Costs beyond gate starts

Each catalog family constructs three engines per mode, with 1,920 total
setup gate evaluations and 3,843 initial node slots. All except dense add
3,840 successor references. The parity family uses 1,629 setup evaluations,
3,168 slots and 3,258 such references. Setup is excluded from the table.
Each heap entry incurs one push, pop and retained deduplication mark.
The following totals cover just the shortlist.

| Mode | Short circuits | Edge visits | Heap entries | Demand calls | Memo hits | Scratch writes | Entries dropped | State writes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| scalar | 3783 | 1962 | 1920 | 10995 | 670 | 6240 | 6240 | 2104 |
| dense | 0 | 0 | 0 | 0 | 0 | 31423 | 30992 | 30744 |
| forward | 0 | 7287 | 7163 | 0 | 0 | 6270 | 5839 | 5839 |
| pull | 98 | 1962 | 1920 | 3080 | 2410 | 1116 | 685 | 1604 |
| auto | 74 | 1998 | 1938 | 654 | 128 | 2402 | 1971 | 1648 |

Each mode handles 679 effective flips in that family. Scalar toggles set
membership on every flip and passes 179 net keys to the scheduler. Packed
methods apply 679 suffix masks, retain and replay 768 receipts and extract
2,304 bits. Forward, pull and auto copy 248 affected input keys. Auto adds
1,409 scan visits, 1,728 watch insert attempts and 72 distinct temporary
watch entries across blocks. The script reports these counters for every
family. Scratch writes include source mask updates and dense words. Memo
hits include reuse during settlement. The units overlap and should not be
summed into a time estimate.

Break-even requires saved gate and scheduling work to cover discovery,
history lookup, extra passes and decoding. For rotating watches, pull
saves just one gate start over scalar while using 6,143 demand calls
against 4,752. Auto declines pull and loses to scalar by 2,425 starts.
For hidden edits, auto matches forward with 591 extra scan visits.
Dense may suit broad output because its inner loop avoids the heap.
No queue history is retained. Working storage is linear in graph size
plus replies. A packed block keeps up to 32 receipts. Each temporal word
holds one node's history for that block.

Full recomputation checks every reply and all nodes after each block.
Additional checks cover 36 seeded DAGs, partial queues, cancelled pulses,
saved replies after engine deletion, and both counterexamples above.
This combines familiar bit-parallel simulation, demand evaluation and
incremental propagation. No novelty claim is made.
