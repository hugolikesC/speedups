# Recovering carrier position on a parcel sorter

A warehouse scanner associates each incoming parcel with the numbered
carrier at the loading point. After a pause, the tracking service needs
the current carrier and direction before it can assign the next scan.
Each independent history contains the last saved state and the subsequent
controller events for one sorter.

## State and events

The loop has 48 carriers numbered 0 through 47. State 0 through 47 means
the numbers increase as the belt moves. Add 48 to the carrier number for
decreasing order.

| Event | Effect |
|---|---|
| 0 | One encoder pulse moves the belt one carrier pitch in its current direction. The numbering wraps. |
| 1 | Reverse the drive without moving the belt. |
| 2 | A completed reference cycle places carrier 0 at the scanner and sets increasing order. |

Passing carrier 0 during normal motion does not trigger a reference cycle.
For example, start at 47 in increasing order. Events 0, 1, 0, 0 move to
carrier 0, reverse and move back to carrier 46. The final state is 94.

## Synthetic logs

Each seed produces 24 independent histories with two or three shifts each.
A shutdown between shifts requires a reference cycle, with probability
two thirds at each break. Each shift has 10 to 15 batches of 75 to 115
pulses. After each batch there is a one in four chance of reversing for
one to five pulses to revisit a missed scan, then reversing again. A
history can have no reference cycle. The table stays fixed across seeds.

## Manual method and limits

Find the last reference event. Its successor is independent of every
earlier state. If there is none, retain the saved state. Split the
remaining log at each reversal and number the runs from zero.
Even-numbered runs follow the starting direction and odd-numbered runs
oppose it. Subtract twice the pulse count in the latter from the total
pulse count to get signed displacement. Apply
the starting direction, wrap modulo 48 and reverse direction for
an odd number of reversals.

Only the final state is required. This method assumes the given table,
one pulse per pitch and a complete ordered log. It cannot recover missed
pulses or report the carriers visited along the way. Searching, slicing
and splitting can all take linear work. The suffix and run lists require
linear temporary space in the worst case, especially with frequent turns.

Run `python3 -B check.py` using Python 3.10 or later. The checks compare
ordered results with chronological table replay on both seeds, all event
sequences up to length four from every state, and long boundary cases.
