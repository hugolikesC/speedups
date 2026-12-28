# Rental car turnaround quotes

A dispatch board previews when each returning car could be rented again. Each ticket asks about one depot, a cleaning package and an arrival time. The fastest eligible bay determines that ticket's completion time. Tied bays give the same time. Every ticket gets a quote in its original position, including repeated tickets. Previews reserve no capacity.

## Data and rules

The depot order is dock, gate, park, hill, east, west, lake and town. Each has three express bays, three wash bays, two detailing bays and two partner bays. A field such as `dock_wash2` gives the first free minute of that bay, from 0 through 2,879 measured from the start of the current day. All 80 fields are present. Changes replace their values before any quotes in the frame.

The integer ticket is `(3 * depot + package) * 288 + tick`, using zero-based indices. The arrival minute is five times the tick, from 0 through 1,435. The table gives service durations in minutes, including transport for partner bays.

| Package | Express | Wash | Detail | Partner |
| --- | ---: | ---: | ---: | ---: |
| 0 Light | 12 | 20 | — | 34 |
| 1 Standard | — | 26 | 37 | 45 |
| 2 Deep | — | — | 52 | 75 |

A bay finishes at the later of arrival and availability, plus service duration. The score is the earliest finish. The second stage rounds up to the next quarter hour, preserving exact quarter hours and continuing past midnight. For example, a light return at minute 540 with the first express, wash and partner openings at 600, 570 and 540 finishes at minute 574 through the partner and receives a quote of 585.

The ordinary board follows 176 tickets over 36 frames. A few tickets can change per refresh. Every sixth frame has no bay edits and the others adjust one to three bays. The adverse board refreshes every quarter hour for 28 frames. After the initial frame, each update replaces all 80 estimates and brings a new list of 128 to 192 tickets. All data are synthetic.

## Reusing a decision

The direct score checks service options in increasing duration order. A bay already free on arrival attains its pool's lower bound. Once that bound cannot improve the current best, later pools cannot improve it either. This makes the fields read depend on the ticket and earlier readings.

The specialist uses the earliest opening per pool. A batch cannot change that minimum unless it edits a previous winner or supplies a lower time. It records all replacements, including losing edits, before reconsidering affected minima. This preserves ties and exposes the right alternative if a winner becomes busy later.

Let P round up to a quarter hour. For a pool opening at r with duration d and arrival t, its quoted time is

```
max(P(r + d), P(t + d))
```

This follows because P is nondecreasing and therefore preserves minima and maxima. Call the first term the floor. A slower pool with an equal or higher floor can never improve the quote. Keeping only strictly decreasing floors in increasing duration order gives a compact description of the whole day. If that description stays unchanged, all 288 quotes remain valid.

To fill a changed profile, start at the lowest floor. The quote stays flat through the last tick with `5 * tick + d <= floor`. It then follows the rising term until that term exceeds the next faster pool's floor. The faster pool takes over because its rising term never exceeds the current one. Repeating this step fills the entire day. All rising sections are slices of the same list because `P(5 * tick + d)` equals `15 * ((tick + (d + 14) // 5) // 3)`. The final gather reads by ticket ID in request order.

A general runtime could track a minimum as a shared intermediate result, then check whether its rounded value actually changed before invalidating consumers. Moving rounding through a choice requires known monotonicity. The specialist also relies on interchangeable bays and a small arrival grid. It builds 6,912 quote slots even for a sparse first frame. Broad updates can force most profiles to be rebuilt.

Run `python3 -B check.py` for direct callback comparisons and independent enumeration of all eligible bays. Checks include hand-computed quotes, simultaneous changes, saved replies and a sweep of all 6,912 ticket codes.
