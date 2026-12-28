# Running event checkpoint boards

Spectators follow pace groups over a 20 km course. Each board lists the
race minute when a group reached a checkpoint, or its estimated arrival
minute if the reading is missing. Several boards can request the same
entry. Each refresh returns a tuple in request order, including repeats.

## Data and scoring

Groups are numbered from zero. Each has 11 positions, the start and ten
checkpoints spaced 2 km apart. Item `11*g + j` names position `j` of group
`g`. Its field `t` followed by the item number holds elapsed seconds, or
`-1` for a missing reading. The start always has a nonnegative reading.
Field `p` followed by the group number gives positive seconds per km.
All fields are present for one to ten groups. Every refresh applies its
whole batch of absolute replacements before answering any requests.

A recorded time needs only one read. For a gap, `score` searches back to
the nearest known reading in that group and adds the remaining distance
times the current pace. `post` rounds seconds to minutes, rounding ties up.

Both streams use eight synthetic groups. The live feed refreshes every
six minutes for 25 frames. Three displays cycle through checkpoint pages.
A page can drop out or a rundown for one group can interrupt the sequence.
Some reports arrive late or get corrected. The adverse stream models a
video editor seeking between race times. Each of 40 frames can reinstate
or withdraw many reports and reorder the shots, with occasional cutaways.

## Sharing predictions and reusing a page

`special` keeps a table of exact seconds and another of display minutes.
At a missing position, the previous resolved time plus twice the pace
gives the new time. Induction from the last observation gives exactly
the score from searching backwards. Every observation resets the sum.

A pace or start change schedules its entire group. Other changes schedule
their own positions. The first frame initializes every group. After all
writes, the algorithm visits scheduled positions in ascending order and
skips ranges already resolved. With unchanged pace, propagation from a
nonstart position can stop at the first unchanged time in seconds. The
next step then has the same input as before. Later edits still have their
own scheduled positions. Even a report equal to its estimate stays in
the observation table so it can block a future change upstream.

Rounding would be unsafe inside this recurrence. At 125 seconds per km,
a correction from 240 to 252 seconds still displays four minutes, yet
two checkpoints later the estimate moves from 740 to 752 seconds and
the display changes from 12 to 13 minutes.

For each new request layout, `operator.itemgetter` gathers minutes by
index. The interface supplies at least eight items, so this always yields
a tuple. Equal consecutive layouts reuse the gather operation. If no
minute changed anywhere, they can also share the last immutable answer.

## Costs and transfer

For `n` positions, `m` edits and `q` requests, a refresh after setup
sorts at most `m` starts, visits at most `n` positions once each and
spends at most linear work in `q` comparing and assembling the page.
The first frame also processes the initial fields. Tables and temporary
storage take `O(n + m + q)` space apart from saved answers. Sparse requests
can waste work on unseen positions. Large changes can force full sweeps.
Changing layouts incur new gathers, even if the displayed minutes match.

A general runtime could separate exact intermediate values from final
display values, then cache one ordered gather over dense result slots.
With opaque callbacks it could track the fields actually read by each
distinct request and refresh those dependencies on reevaluation. Sharing
intermediate predictions additionally requires exposing the recurrence.

Run `python3 -B check.py` in this directory. Checks cover both streams for
seeds 1 and 2, full ordered replies against fresh evaluation, input and
output bounds, a worked example, withdrawals and simultaneous edits with
permuted fields. A small exhaustive check covers all 324 transitions
between 18 combinations of two paces and two optional readings.
