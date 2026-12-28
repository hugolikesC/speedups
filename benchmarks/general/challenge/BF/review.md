# Repetition at a different boundary

**The main limit is whether a state repeats soon enough.** The submitted
method transfers to deterministic word transitions with a passive additive
counter and only batch-boundary observations. Every state variable affecting
future actions must participate in the recurrence. Discovering a cycle can
cost extra work on runs that end before it appears.

The high-capacity packing family gives a strict counterexample to useful
word recurrence. Each lot weighs at most 109 × 7 × 11 = 8,393. A seal
removes at least 9,000 − 11 + 1 = 8,990 units. Equal loads at two different
word boundaries would require the intervening positive mass to equal the
removed mass. This is impossible. The submitted method therefore still
scans all 7,897 and 7,551 items on the two test seeds, plus discovery work.

The competitor changes the boundary. It sums a kit once, tests whether
the whole lot fits, and otherwise locates the next carton start by binary
search on periodic prefix sums. A repeated offset in the kit gives a cycle
in consumed weight and seals. Skip only to starts strictly before the end,
so an exactly full last carton stays open. There are at most as many offsets
as items in one kit. The adverse lots require at most one seal each.

For patrols, expressing position along the robot's forward and left axes
removes absolute orientation from the cycle key. Straight runs fold at the
walls, and heading is recovered from turns and contact parity. For worker
routing a dense cursor table replaces general state lookup. The latter
still relies on recurrence. These alternatives exploit domain structure
and can spend more on setup for short words. Patrol history may grow to
the smaller of the copy count and the number of grid cells.

Run `python3 -B check.py path/to/trial.py` with the reviewed file. All
comparisons use ordered states, cumulative totals and exact result types.
These are work bounds and correctness checks. No timing conclusion follows.
