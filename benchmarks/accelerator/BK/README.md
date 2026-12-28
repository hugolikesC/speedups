# Park attraction wait forecasts

A park planner picks ten visit options with the shortest displayed queue times. An option is a route to an attraction at a proposed arrival time. Two routes may put a visitor at the same ride at the same time. They have the same forecast and both keep their places in the list.

## Inputs and output

An item is 13 times the attraction number plus a slot. Attractions 0 through 17 are grouped into three consecutive zones of six. Slots 0 through 12 run from now to one hour ahead in five-minute steps. Each frame replaces all the indicated estimates before ranking its own options. Arrival times are relative to the current forecast. A new frame need not advance by five minutes.

The 78 required integer fields have the following inclusive ranges. Replace r with the attraction number and z with the zone number.

| Field | Range | Meaning |
| --- | --- | --- |
| rate_r | 0 to 120 | People served per minute when running. Zero means closed for the forecast. |
| line_r | 0 to 10000 | People already waiting |
| hold_r | 0 to 60 | Minutes before service starts |
| joins_r | 0 to 120 | People joining per minute |
| wave_z | 0 to 60 | Minute of a show exit, with zero meaning no exit in this forecast |
| extra_z | 0 to 1000 | Extra people joining each attraction in the zone at that exit |

During each minute, regular arrivals join and then service removes up to the service rate once the hold has elapsed. A show crowd joins after service in its exit minute. An option arriving then is behind that crowd. Once a visitor joins, later arrivals queue behind them. The model measures time until reaching the front, including any remaining hold, with fractional minutes of service rounded up to whole seconds. A closed ride scores -1 and requires only its rate. A visit now needs no arrival estimates. A future visit needs the crowd size only if the show exits by that visit.

The display rounds seconds up to the next multiple of five minutes, with zero preserved and an upper limit of 120 minutes. The ranking value is the negative of this display. Closed options get -125 and can fill spare places. Select the first ten zero-based positions by decreasing value, then increasing position. For instance, waits of 360 and 600 seconds both display as ten minutes and the earlier position wins the tie.

## Request streams

Ordinary traffic rotates among three entrance panels for twelve rounds. Each panel lists feasible visits to two neighboring zones in arrival order, including a second route to one attraction. In every other round a detour delays one route on one panel. A frame refreshes at most two local lines, sometimes changing arrival or hold estimates too. Show updates and a change of which ride is closed affect several options at once.

Adverse traffic batches eight to fourteen independent groups per frame. Each group considers four attractions in three consecutive slots. The service refreshes twelve to eighteen line and arrival estimates and a zone forecast each frame. This changes both the requests and many of their inputs.

## Specialist

Each call builds an inverse map from fields to bit sets of affected rides. All rides start dirty. A changed local value marks one ride and a changed zone value marks six. The union of marks lets the specialist rebuild each affected ride once after all replacements. The resulting byte table maps the 234 possible items to tiers from 0 to 24, with 25 reserved for closed rides.

For an open ride with service rate r, let B be the line plus r times the hold, and let s be arrivals per minute minus r. In units of people, the work ahead at minute t without a show exit is max(0, B + st). The hold contributes the service that must elapse before the line can drain. If a show exits at positive minute w, add the crowd size plus max(0, -(B + sw)) to the linear expression from w onward before clamping. This correction discards unused capacity from an earlier empty queue. The first affected slot is the ceiling of w divided by five. The specialist steps the expression by 5s per slot and adds the correction once.

One tier covers 5r people of work. Rounding up to seconds and then to five-minute units equals rounding the work up directly in units of 5r, since each threshold is a whole number of seconds. Clamping the tier to 0 through 24 therefore gives the same ordering as the display.

A byte translation gathers tiers in the current request order. On a ranking miss, the specialist searches the vector for tier 0, then tier 1 and so on, scanning each tier in increasing position order until it finds ten positions. This includes repeated items and resolves ties even at the boundary.

## Reusing a ranking

The cache stores the tier vector with every tier worse than the tenth position's tier replaced by one common marker. All ties at the boundary stay visible. The next lookup tries the last boundary for this layout, falling back to the previous frame's boundary on an unfamiliar layout. A hit requires equality of the complete masked vectors, including their lengths. The stored vector preserves at least ten positions. All visible tiers match at the same positions, and every hidden position in the new vector is worse than every visible tier under the proposed mask. Hence the same ten positions win in the same order. A wrong prediction can cause a miss. A miss always ranks the original vector and saves the result under its actual boundary.

A general runtime can use this rule after any deterministic score projection with a total order and positional ties. It needs an unambiguous marker, an exact comparison and the requested count as part of the contract. Different layouts can share a result when their masked vectors coincide. Dense bounded item and tier codes make translation convenient here. Wider domains could use arrays of ranks with a separate visibility mask and a consistent ordering across entries.

Every request still requires gathering its values and inspecting the resulting vector. A miss can scan it for up to 26 tiers. The cache retains at most one new layout and one new masked vector per frame, plus answers and up to 26 translation masks. Everything is local to one call. Static field subscriptions also refresh unused slots and closed rides. Sparse requests, widespread updates or few recurring rankings can leave little benefit from this extra work.

## Checks

Run `python3 -B check.py` to compare complete answers with fresh scoring and sorting and to check the queue arithmetic against a minute-by-minute model. The checks cover both streams for seeds 1 and 2, a hand-ranked panel, changes across the cutoff, closures, crowd timing, duplicate items at distinct positions and frame prefixes. The distinct masked vector counts use the actual tenth-place threshold in each frame. They count possible reuse and do not measure lookup hits or elapsed time.
