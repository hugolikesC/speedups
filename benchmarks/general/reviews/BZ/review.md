# Editable scans in a weekday planner

**This is a useful niche optimization.** Local edits saved many byte moves.
Rotating a queue favored the dense competitor. Even a correct early stop
requires that each output encode the full running state, and exporting an
immutable result after every edit still costs at least its length. I found
no ordering, correctness or saved-answer failure.

## Transfer and comparison

A schedule starts on weekday 3. Each byte below 128 advances by that many
days. A high bit sets a fixed weekday from the lower seven bits. Reduce
modulo seven after every event and emit the weekday. An insertion changes
subsequent dates until a fixed appointment realigns the schedule.

All four methods accept the same fixed, pure byte transition, initial state,
input and capacity. An edit replaces a valid half-open interval in the current
input, staying within capacity. Calls are sequential. Each edit returns a
full immutable byte string in event order.

* **Peer** is the reviewed two-column gap method with geometric checks.
* **Each** is an independent dense competitor. Shift the raw tail on size
  changes and check the corresponding old state after each repaired byte.
* **Control** uses the peer's gap positions and probe schedule, but moves
  only input bytes. Like Each, it retains the last exported answer.
* **Double** changes Control's checks to logical distances 1, 2, 4, 8, ...
  from the start of the surviving suffix, capped at its length.

The last export already provides stable checkpoints. For a replacement of
[a,b), write the inserted states and r repaired states into scratch space.
Join views of the first a old states, this new middle and the old result
starting at b+r. At a match, all subsequent input and starting state agree,
so induction gives the remaining outputs. No state column needs relocation.
For every state Peer moves, Control saves one byte read and one byte
written. It keeps the last answer alive even if the caller
drops it, adding up to one old result's length at peak.

## Where physical clipping hurts

Take a group of width w = 4^p following s = (w-1)/3 processed tokens.
Put the gap one token into that group and the first fixed appointment
immediately after the gap. Change the first duration by one day. The first
matching suffix state is at t = s+2. The peer checks the one-token fragment,
then advances to width 4w. With enough tail it processes s+1+4w tokens.
The ratio to t approaches **13**.

This is tight for one gap. Before a group of width W, the processed length q
is (W-1)/3 minus at most one earlier clipping loss. The earlier group had
width at most W/4 and processed at least one token, so the loss is below
W/4. Hence W < 12q+4. If the first match falls in this group,
t >= q+1 and the processed length is at most q+W < 13t. Double processes
less than 2t for any positive t, with logarithmically many comparisons,
because the next logical power of two is below 2t. Immediate agreement
needs zero suffix callbacks. If no agreement occurs all methods scan the tail.

## Evidence

Cells show **transition calls / explicit byte writes** across all edits.
Each case starts with 2048 tokens and capacity 2112. Setup per method adds
2048 calls, 4224 zeroed bytes and 2048 bytes each for input, computed states
and first export, totaling 10,368 writes.

| Schedule | Edits | Each | Peer | Control | Double |
|---|---:|---:|---:|---:|---:|
| Clustered changes | 32 | 311 / 118197 | 568 / 69546 | 568 / 67841 | 394 / 67667 |
| Rotating tail | 32 | 152 / 73864 | 268 / 98508 | 268 / 82156 | 187 / 82075 |
| Clipped group | 17 | 1410 / 38222 | 17778 / 56552 | 17778 / 54590 | 2066 / 38878 |
| No fixed dates | 16 | 32768 / 65552 | 32768 / 65552 | 32768 / 65552 | 32768 / 65552 |
| Match at five | 16 | 96 / 32880 | 96 / 32880 | 96 / 32880 | 144 / 32928 |

For a rotating window of h events, delete the oldest event and append a new
one. Starting with the gap at the end, Each moves h-1 bytes per pair,
Control and Double move 2(h-1), and Peer moves 4(h-1). Here h = 512.
Prefer dense storage for this pattern. For the clipped schedule, Double
saves 15,712 transitions but uses 146 comparisons versus Peer's 114.
Each uses 1410 comparisons. At a fifth-token match the peer lands exactly
while Double overshoots. With no fixed dates Double adds 80 comparisons
over Peer without avoiding any callbacks.

On clustered edits Peer saves 48,651 writes versus Each but runs 257 extra
transitions. It pays off only if the saved movement and 208 avoided
comparisons cover those calls and the extra gap and scan bookkeeping.

Writes include patch bytes, raw and state moves, one state per transition
and every exported byte. Edit reads equal writes plus seed and checkpoint
reads. The demonstration lists these counts, comparisons, contiguous moves
and scan segments separately. It excludes test oracles, allocation metadata
and interpreter overhead. No elapsed-time inference follows.

Run `python3 -B independent.py` standalone, or pass the reviewed
`experiment.py` as its sole argument to include Peer. Checks compare
complete bytes, logical inputs, callback counts and retained replies after
engine release. They cover 882 cut/interval/patch combinations, empty
storage and five members of the clipping family. The approach combines
familiar gap buffers, scan convergence and reuse of immutable results.
