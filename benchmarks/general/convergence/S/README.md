# Closing counts for customer service dispatch trays

A support desk can hold up to 16 unclaimed follow-ups in its local tray.
At shift end the dispatcher needs the number left at each desk. Each
independent log begins with a carry-over count. Its bytes record attempted
actions, including attempts made while the tray is empty or full.

| Byte | Action |
| --- | --- |
| 0 | Offer one new follow-up |
| 1 | Claim up to one follow-up |
| 2 | Transfer a pair of follow-ups to this desk |
| 3 | Claim a batch of up to three |

Offers fill available slots and excess work stays outside this tray.
Claims take only available work. For example, offering a pair at 15
fills the tray to 16. A subsequent batch claim leaves 13. Every event
has several possible outcomes depending on the incoming count.

## Synthetic shifts

`cases(seed)` supplies one transition table and 48 desk histories.
Each covers eight to eleven hours with 90 to 160 events per hour.
Incoming work is more common during morning and post-lunch peaks.
The mix varies by desk and hour. One in ten incoming actions offers
a pair and one in fourteen claim actions requests a batch. These are
model choices. The logs contain only event codes and initial counts.

## Manual calculation

`special(label, table, histories)` returns a tuple of final counts in
input order. Each event adds a fixed signed step, clipping at zero and
capacity. The middle state has room for all four steps, so reading that
column of the supplied table recovers their sizes.

For a trailing segment, track its net step and the greatest and least
running sums seen while reading backward, including zero. Until the
answer becomes independent of earlier events, this segment maps any
entry count to the count plus the net step, clipped between the greatest
sum and capacity plus the least sum.

To see why, prepend one event. Its own clipping, shifted by the old net
step, spans the old net through capacity plus that net. This interval
contains the current output bounds. Applying those tighter bounds makes
the intermediate clipping redundant. Update the net and intersect the
old bounds with the range from the new net to capacity plus the new net.
If the new range falls entirely above or below the old range, every
input gives the nearer old endpoint. Touching at one point also fixes
the answer. Earlier actions can then be skipped.

Short logs use forward replay. For longer logs the backward calculation
is limited to 256 events. If ambiguity remains, replay the untouched
prefix forward and apply the segment rule to its result. Alternating
offers and claims can preserve distinctions throughout a shift. The
budget limits speculative work and never determines the answer by itself.
This method relies on fixed clipped steps and gives only occupancy.
The answer contains no count of overflow or successful claims.

Run `python3 -B check.py` with Python 3.10 or later. The checker compares
against chronological replay and checks the transition rules separately
using a tray of tokens. It also constructs one example of every distinct
mapping from initial counts to final counts reachable under these rules.
