# Cycling routes with a shared rest stop

A ride planner shows six destination cards with the earliest planned
arrivals. All rides start together. A card uses one of twelve approaches
to a trail hub, includes one ten-minute rest stop, and ends with a local
leg of zero to fifteen whole minutes. Its integer code is 16 times the hub
number plus the local minutes. Different destinations can have the same
code. The result contains card positions, so both can appear.

## Conditions and ranking

There are four districts, each with three hubs, three regular stops and
one reserve stop. At hub h the selected path is twice h plus the current
diversion flag. Its assigned stop can change. If that stop closes, use its
district's reserve stop and add the connecting time. Only the queue at the
selected stop matters. All changes in a frame take effect together.

| Field family | Count | Meaning and allowed values |
| --- | ---: | --- |
| detour | 12 | Zero for the usual path, one for the diversion |
| ride | 24 | Path riding time of 600 to 7200 seconds |
| stop | 24 | Assigned regular stop number from 0 through 11 |
| closed | 12 | Zero for open, one for closed |
| link | 12 | Extra ride to the reserve stop, 0 to 1200 seconds |
| wait | 16 | Queue of 0 to 1800 seconds, with reserve stops numbered 12 through 15 |

Field names append an underscore and the zero-based index. The score is
the total trip time in seconds. The second stage rounds up to a five-minute
planning slot and negates the resulting minutes. Higher values therefore
mean earlier slots. Ties go to earlier positions, even if the raw trip
times differ. For example, a card taking 24 minutes can precede one
taking 21 minutes because both occupy the 25-minute slot.

## Traffic

Both synthetic streams have 32 frames with 128 to 192 cards per frame.
Each card has a two-thirds chance of drawing from the selected district.
Otherwise it draws from the whole network.

* The ordinary view holds the same cards for eight frames. Local updates
  revise queues and riding times, toggle a closure and a diversion, then
  reassign a stop. The panel redraws once without changes. A new district
  search starts the next group of frames.
* The adverse view compares alternative event-day plans while changing
  the card list on every frame. Each new plan revises the network's
  riding times, diversions, assignments, closures and queues together.
  A change can redirect several later reads at once.

## Specialist and reusable shortcut

The state-dependent portion ends at the hub. The specialist evaluates
these twelve subtotals on the first frame and after each nonempty change
batch. This follows the current conditions afresh, including values that
were irrelevant when they last changed.

Let B be a hub subtotal in seconds, m its ceiling in minutes and d the local
leg in minutes. For any integer slot j,

```
B + 60d <= 300j    exactly when    m + d <= 5j
```

Thus rounding B up to minutes first preserves the final slot. A table
maps minutes 0 through 195 to five-minute slots. Each hub needs just
sixteen consecutive entries starting at m. A changed subtotal that stays
in the same rounded minute leaves the entire block unchanged.

All 192 card codes fit in a byte. Translating the ordered card list through
the assembled blocks gives one slot per position. The specialist scans
slots from earliest to latest and finds positions from left to right until
it has six. It never merges duplicates.

With the same ordered cards, a previous reply remains valid when no
winning hub changed its block and every changed hub's earliest possible
slot is strictly later than the old sixth slot. The winners still have
the same keys and no changed card can displace them. Equality must trigger
a new search because an earlier position could enter on a tie.

A general runtime could separate an expensive computation shared by a
small set of groups from a cheap per-item adjustment. Cache the smallest
intermediate value that preserves the final projection for every allowed
adjustment. A certified bound on each changed group can then protect an
existing ranking. Applying this rule requires a proof about the projection
and all allowed adjustments. Equal results for one example are insufficient.

This implementation relies on a compact catalogue and a bounded range
of arrival slots. It can evaluate unused hubs, compare a whole card list
for equality and scan the list once per visited slot. Many more hubs or
a much finer time scale would reduce the appeal of this representation.

## Checks

Run `python3 -B check.py` with Python 3.10 or later. The checker evaluates
every card from current fields, independently checks the time arithmetic
and stably sorts positions by the final score. It also checks a hand-worked
sequence, delayed effects of hidden changes, a tie entering at position
zero, reversed lists, maximum times and 2048 identical cards.

| Seed | View | Card evaluations in full replay | Hub subtotals in specialist | Frames tied across cutoff | Changed replies over 31 transitions |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | Ordinary | 5288 | 300 | 32 | 17 |
| 2 | Ordinary | 4760 | 300 | 32 | 10 |
| 1 | Adverse | 5071 | 384 | 25 | 31 |
| 2 | Adverse | 5113 | 384 | 27 | 31 |

The subtotal counts follow from the number of nonempty change batches.
They exclude table updates, list translation, selection and reply construction.
