# Replay binary edits with signed integers

Each job supplies a complete queue. Every assignment returns the previous
control bit and one observed bit **after that edit**. An observer can see
a brief change even if the control returns to its initial value. The job
also returns all final controls and all final outputs.

## Input and example

A payload is `(kind, specification, initial_controls, edits)`. Each edit
is `(control_index, assigned_bit, output_index)`. All sequences are tuples,
bits are integers 0 or 1 and indices start at zero. Only valid inputs are
supported. Queries cannot change later edits during replay.

```python
from trial import direct, strong, optimized

# One switch swaps two audio channels. Observe channel zero after each edit.
job = ("audio", ((1, 0), ((0, 1, 0),)), (0,), ((0, 1, 0), (0, 0, 0)))
expected = (((0, 0), (1, 1)), (0,), (1, 0))
assert direct(job) == strong(job) == optimized(job) == expected
```

| Job | Specification and output | Strong control |
|---|---|---|
| `first` | In `rail`, event zero is reachable. Each following event lists inbound pairs of an earlier event and a service control. Any enabled connection from a reachable event suffices. Outputs cover all events. | Search enabled predecessors of the watched event, stopping at the origin. |
| `second` | In `kits`, controls describe available part types. Each recipe appends a good available from either pair in `(a, b, c, d)` using earlier goods. Availability consumes no stock. Outputs include parts followed by assemblies. | Build dependency masks, then propagate only changed availability in recipe order. |
| `third` | In `audio`, the specification gives input signal bits and an ordered patch list. Each `(a, b, switch)` swaps two channels when enabled. Outputs are the resulting channel bits. | Compile predecessor links and trace only the selected output back to its source. |
| `adverse` | A small audio panel receives mostly redundant assignments. | Same audio control. |

Each sample has 240 edits. The direct implementation materializes a scalar
snapshot on the first edit and after every effective change. The strong
controls include any setup and final snapshot they need.

## Shared optimization

Represent the entire time history of a control with one signed Python
integer. Start at 0 or −1, repeating the initial bit indefinitely. At edit
j the sign gives the old bit. If the assignment changes it, XOR with
`-1 << j` to flip only the suffix beginning at bit j. By induction, each
completed low bit is the correct post-edit state and the high bits repeat
the current state.

Run each domain calculation once with bitwise operations on those words.
A switched exchange XORs the masked difference into both channels. Each
bit position evolves independently, so shifting an output by j and masking
with 1 gives the requested observation. Signs give the final state. No
history survives the call except the requested result.

For K edits, N controls, M output positions and P connections, recipes or
switches, scalar recomputation takes O(K + (1 + changes)(N + M + P)) time.
The strong methods depend on the paths or affected recipes visited. Reverse
search can visit the whole timetable, switch tracing can traverse the full
patch and a recipe update can reach every dependent assembly. The recipe
masks also incur arbitrary-width integer costs.

With L integer limbs per K-bit history, packed work is bounded by
O((K + N + M + P)L), including construction and decoding. Extra storage is
O((N + M)L + K) limbs or references. Long queues increase shift and copy
costs. Small, sparse or mostly unchanged jobs may favor scalar replay.
Packing requires independent Boolean operations and a batch boundary
before any response can affect subsequent input.

## Replay

Run `python3 -B check.py` here with Python 3.10 or later. The check imports
`trial.py` by file path, compares all three functions with independent
prefix calculations for both seeds, and covers empty jobs, small exhaustive
edit sequences, word boundaries, input stability and saved replies.
