# Challenging an editable byte-map history

The useful transfer is to long, frequently revised sequences of operations on
a small fixed domain. Exact maps compose in order even for irreversible
operations. An edit only affects the summaries above its position. This
works for simulation, inventory and palette histories when the final state
captures everything observable.

The competitor changes the bottom of the index. For a catalog of c maps
and n operations, it pays for all c² ordered pairs only if c² does not
exceed floor(n/2). A trailing single operation stays separate. Board maps
start as toroidal shifts with wall edges patched. Palette swaps instead
build four-operation leaves by exchanging two entries at a time in reverse
program order. Prepending a swap exchanges the corresponding inputs to
the suffix. A single rendering skips the index entirely.

A compact binary heap places the first logical leaf at the next power of
two at least as large as the leaf count, wrapping into the remaining leaf
slots. This preserves order without padding. Replacement stops at an equal
map, retaining the corrected descendants. Answers are immutable snapshots.

| Job | Submitted setup compositions | Competitor setup compositions | Other competitor work |
|---|---:|---:|---|
| Route, 1,024 moves | 1,023 | 527 | 16 of the 527 build the pair table |
| Stock, 768 orders | 768 | 447 | 64 of the 447 build the pair table |
| Edited palette, 512 swaps | 511 | 127 | 512 two-entry exchanges |
| Archived palette, 4,096 swaps | 4,095 | 0 | 4,096 two-entry exchanges |

These count full 256-entry compositions from the program shapes, excluding
catalog setup, indexing and rendering. The strongest failure case for an
edit index is a one-shot sparse permutation history. Its reverse sweep
needs just one working permutation and one pixel pass. With edits, Python
exchanges, map equality checks, freezing answers and full-image rendering
can outweigh fewer compositions. No elapsed-time conclusion follows.

Run `python3 -B check.py /path/to/trial.py` with the reviewed module.
The checks use both seeds, scalar reference cases, odd leaf counts,
overlapping swaps, signed limits, retained snapshots and changes hidden
until a later edit.
