# Feed drive command log

Replay a synthetic feed roller's commands after a recording is corrected.
The result is the final mode and signed displacement in fine steps. The
roller starts engaged, moving forward in fine mode. Each byte stands alone,
so a recording can end immediately after a switch.

| Byte | Effect |
| --- | --- |
| 0–252 | Send that many pulses. Zero is idle. |
| 253 | Toggle bit 0 between fine and coarse. A coarse pulse counts as eight steps. |
| 254 | Toggle bit 1, which disengages the drive when set. |
| 255 | Toggle bit 2, which reverses the sign when set. |

Switches add no displacement. A disengaged drive still accepts switches.
In this example an earlier clutch command silences the first three pulse
counts and makes the final 20 pulses move the roller backwards.

```python
from workload import cases, special

_, transitions, costs, _ = cases(1)["feed-drive-log"]
log = special(bytes([4, 253, 2, 255, 1, 254, 20]), transitions, costs)
assert log.value() == (7, 12)
assert log.replace(0, 0, bytes([254])) == (5, -160)
```

## Reinterpreting an unchanged suffix

The specialist uses these exact tables. For a segment entered in mode zero,
it stores a switch mask `m` and four signed pulse totals `v`, indexed by
the two low mode bits. Reversal supplies the sign. Totals for disengaged
pulses must survive because an earlier edit can engage the drive. For the
whole log, the answer is `(m, v[0] + 8*v[1])`.

Starting the segment in mode `s` changes the exit mode to `s ^ m`. It
permutes the pulse totals by XOR with `s & 3` and negates them if bit 2
is set. Call this operation `T(s)`. Two such operations compose by XOR.
Adjacent summaries thus combine in order as

```text
(a, u) followed by (b, v)  =  (a ^ b, u + T(a) v)
```

For a change near the front, take the prefix through the edited interval.
Its old and new totals are `u` and `w`. Let `d` be the XOR of their masks.
If the old whole-log totals were `V`, the retained suffix contributed
`V - u`. The updated totals are

```text
w + T(d) (V - u)
```

This works even when **every mode in the suffix changes**. Near the other
end, the specialist instead reconstructs the unchanged prefix's exit
mode `p` by XORing the total and old suffix masks. For old and new suffix
totals `u` and `w`, it uses `V + T(p) (w - u)`. If the edited pieces have
equal masks, the retained suffix stays in the same modes. In that case
the specialist needs only the pieces' totals and the entry mode, which
it finds by counting switches modulo two on the nearer side. Equal
summaries still require saving changed bytes for later cuts. The argument
depends on reversible toggles. An absolute reset could merge distinct
entry modes and would need a different update rule.

## Cost and limits

The log lives in a reversed bytearray so edits near the logical front
usually shift only a short tail. Three backwards search cursors locate
switches. Each resumes strictly before its own last hit. Between switches,
`sum` adds pulses in bulk because their order has no effect in one mode.

Setup and retained space are linear in log length. Reading the answer
costs constant time. With `r` bytes removed, `k` inserted and unchanged
ends of lengths `a` and `b`, accounting scans at most
`k + min(a + b, r + min(a, b))` bytes of segments, each a constant number
of passes. The engine scans the new log when the removed piece is at
least as long as both surviving ends. A resize or an edit near the
logical end can still move the entire buffer. Temporary copies include
the reversed insertion and slices of pulse runs. Dense
switches require a Python iteration per switch.

## Reproduce

Run `python3 -B check.py` with Python 3.10 or later. The two seeded logs
start with 32 long runs and receive 80 changes plus one empty edit each.
The changes include recovery of older packets, retransmission removal,
switch corrections and later arrivals.
A separate table walker verifies every answer. Tests also cover arbitrary
bytes, empty logs, all eight entry modes and interleaved instances.
