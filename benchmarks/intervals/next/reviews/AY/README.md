# Auditing interval summaries with ordered tray packing

Each tray holds 17 units. A box that does not fit starts a fresh tray.
The state is the amount already packed in the current tray. A reply
includes the outgoing state, box count, number of trays opened, space
left behind and the first and last 27 placements. Each placement gives
the source position, size, starting position in the tray and a Boolean
indicating whether the box opened a tray. The two ends together cover
every placement in the tested array ranges.

The ordinary stream edits box sizes, reviews overlapping sections and
previews runs of identical boxes. The adverse stream first repeats a
three-unit box starting at state 6. Five boxes return to state 6.
From state 1, six boxes lead to state 3 on the same cycle, one step
short of the original starting point. Stopping before, at or after
that point tests whether sharing a cycle preserves placement order.

The stream also varies whole turns and remainders past the recent
product and exact run cache limits. It then revisits overlapping
ranges across a shared split after duplicate edits, changes on both
sides, a dense replacement and a clear. The last block is incomplete.

## Independent checks

The range oracle tracks free space directly. For repeats it counts
how many boxes fit in the initial tray, divides the remaining count
into trays and computes the requested placements by position. This
works up to the maximum 63-bit repeat count. Opaque items and summaries
reject comparisons, hashing and truth tests. Replies are checked
recursively for exact types and order, then checked again in reverse
request order after releasing the engines.

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py`
with the two reviewed modules. A mismatch raises an exception.

| Stream | Queries | Repeats | Replacements | Clears |
|---|---:|---:|---:|---:|
| Ordinary | 34 | 16 | 9 | 1 |
| Adverse | 121 | 332 | 3 | 1 |

Both engines matched the oracle on these 517 operations per engine.
All 1,006 retained replies across the two engines also matched. For
long runs the specified reply exposes only totals and the two ends.
The audit does not cover every transition graph, the single-state
storage path or eviction of the entire transition table.
