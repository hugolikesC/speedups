# Theatre rehearsal booking extensions

A theatre planner compares rehearsal calls with openings in a hall calendar. For every proposed pairing it displays how many extra quarter-hours to request. Each pairing is independent. Seeing a possible fit does not reserve a hall.

A frame contains the full grid in call order, then opening order. Each cell carries its current conditions in one nonnegative 22-bit integer. A change of crew or rehearsal type produces replacement cells in the next grid. There are no separate shared fields. Repeated cells keep all their positions in the answer.

| Bits, low first | Meaning |
|---|---|
| 0–5 | Available quarter-hours, 0 to 63 |
| 6–10 | Working quarter-hours minus one, giving 1 to 32 |
| 11–14 | Number of scenery panels, called flats, 0 to 15 |
| 15–17 | Number of lighting banks to check, 0 to 7 |
| 18 | The set is already standing |
| 19 | A separate booth crew is available |
| 20–21 | 0 table read, 1 stage blocking, 2 technical rehearsal, 3 dress rehearsal |

## Local scheduling rules

The synthetic theatre inserts a quarter-hour for notes after each six working quarters if more work follows. A table read takes five minutes to set up and five to clear. For stage calls with scenery already standing, those same times apply to the deck. Otherwise the deck takes 10 minutes plus three per flat to prepare and five minutes plus two per flat to clear.

Technical and dress calls also require six minutes plus four per lighting bank for booth checks. A separate crew can do these checks during deck preparation, so the longer of the two times determines readiness. With one crew the times add. A dress call adds 20 minutes to seat the audience and ten to clear the house.

`score` returns signed minutes over the opening, including preparation, notes and clearing. `post` rounds positive overruns up to whole quarter-hours and returns zero for a fit.

For example, seven working quarters require 120 minutes including notes. With five flats to install, three lighting banks and one crew, a technical call adds 25 minutes of preparation, 18 of checks and 15 of clearing. In a 135-minute opening the overrun is 43 minutes, requiring three extra quarters. Adding a booth crew reduces the overrun to 25 minutes and the request to two quarters.

## What can be shared

Let T be turnaround minutes and D be working quarters plus notes minus available quarters. Rounding up `T + 15D` to a count of quarters gives `ceil(T / 15) + D` before clamping at zero. This follows because D is an integer. The specialist can therefore reuse one rounded turnaround across different work lengths and opening sizes. It clamps only after adding D.

The specialist constructs a 32-entry occupancy table and a 2,048-entry turnaround table per call. It fills the table-read and blocking entries from one fixed allowance and 16 deck calculations. Each new technical calculation also supplies the matching dress entry, exactly two quarters higher. A standing set makes all 16 flat counts interchangeable. At most 16 + 2 × 8 × 17 = 288 turnaround calculations cover the domain. All lookups still include the work and opening terms.

A runtime could separate an integer shift from a rounded expression and memoize the smaller expression by the inputs used along each branch. The branch selectors must remain part of that decision. Switching from blocking to a technical call makes the lighting and crew inputs relevant. Rounding by the same rule would need a new proof if the openings were in arbitrary minutes.

## Revision patterns and limits

Both streams contain 28 full previews. In ordinary planning a single production revises a call, inserts or removes an opening, or changes a hall condition. The adverse stream previews different touring programmes and venue options, so complete cells recur less often. The specialist also caches complete replies per cell. It drops this cache after the first two frames if fewer than one in five accesses hit. Later changes in reuse can make that choice costly. All state stays within one job.

On the first ordinary seed, 4,994 cells contained 387 distinct integers and required 55 turnaround evaluations by the table rules. The adverse stream contained 4,671 cells, 4,579 distinct integers and 254 turnaround evaluations. These counts exclude table filling, cache operations and building each complete reply. Small grids may not repay setup. A larger condition space would also make dense tables less attractive.

Run `python3 -B check.py` to compare complete replies with fresh scoring and a separate calculation that adds each working quarter and pause. The checks include hand-calculated changes of crew and call type, reversed grids, all turnaround profiles and the rounding identity across the full range of net durations.
