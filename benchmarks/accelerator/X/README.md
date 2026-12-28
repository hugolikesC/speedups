# Community hall room changeover review

A coordinator reviews the twelve room assignments with the largest setup shortfalls. The board covers a schedule of separate events. Two recurring events can have identical requirements and still occupy different places in the review queue. The preview estimates each setup independently and makes no reservations.

## Assignments and priorities

Each frame replaces the specified room and crew settings before presenting a complete ordered board. A booking is an integer with these fields, counting bits from zero at the least significant end.

| Bits | Meaning |
| --- | --- |
| 0–3 | Available changeover time in five-minute blocks, 0–15 |
| 4–7 | Room number, 0–11 |
| 8 | Projection requested, 0 or 1 |
| 9–10 | Standing, seated, workshop or seminar, in that order |
| 11–17 | Expected attendance, 1–127 |

Each room has an attendance limit, reset time in minutes, ready chairs, ready tables and an installed screen flag. Limits and chairs range from 0 to 127, tables from 0 to 64 and reset time from 0 to 60. A flag is 0 or 1.

Start with reset time. Seated events, workshops and seminars add one chair trip per six missing chairs, rounding up. A workshop needs one table per four people and a seminar one per two, rounding up. Each missing table adds one move. The shared trip and move times each range from 1 to 12 minutes. Projection without an installed screen adds the shared mobile screen delivery time of 0 to 60 minutes. A value of −1 means none is available.

Subtract the changeover allowance. An attendance above the room limit or an unavailable required screen gives a fixed shortfall of 60 minutes. Round a positive shortfall up to five-minute blocks and cap at 12. Zero and negative shortfalls give band 0. Rank by descending band and then ascending position in the current board.

## Two workloads

The ordinary board has four weeks of 48 assignments each. Recurring activities share profiles. Between refreshes a small number of bookings change attendance, equipment, allowance or room. Individual rooms change their standard setups, and a mobile screen briefly becomes unavailable. Some refreshes leave the board intact.

The adverse board represents alternative event fair layouts. Each refresh replaces the roster with 144 to 224 bookings, revises equipment in half the rooms and updates crew times. Both workloads contain 32 frames.

## What the specialist reuses

The room cache stores setup blocks before subtracting the allowance. For setup time T and an integer allowance of g blocks, rounding up (T − 5g) / 5 is exactly rounding up T / 5 and then subtracting g. Clipping comes last. A blocked assignment uses a cached value of 27 so even the largest allowance leaves band 12. Thus one preparation calculation can serve multiple bookings with different gaps.

For example, a seminar for 14 people with eight chairs and two tables needs one chair trip and five table moves. A five-minute reset, three-minute trip and two-minute moves total 18 minutes. The cached four blocks give band 3 with a five-minute gap and band 2 with a ten-minute gap.

A room edit clears its cache. Shared changes can skip rooms where the resource cannot be needed. An installed screen rules out delivery. Enough chairs for the room limit rule out chair trips, and half as many tables as the limit, rounded up, cover even seminars. Changes to those room facts themselves always clear the cache.

On equal-length boards, an identical item in an unaffected room keeps its band. If every changed band ranks strictly below the previous last winner both before and after the change, all winners and their ordering are unchanged. The comparison includes the position tie break. Otherwise the specialist collects positions into thirteen bands in input order and reads the highest bands first. A board length change always triggers this ranking step.

## Transfer and limits

A runtime can record the fields actually read for each calculation. If the item and all recorded values agree on the next frame, a deterministic calculation follows the same branches and obtains the same answer. The checker found this condition at 5,500 and 5,523 of 6,144 ordinary positions for the two seeds, including the initial frame in each denominator. Neither fair stream had a qualifying position. These are opportunities for reuse under exact read tracking. The specialist uses coarser room invalidation.

A second reusable rule is to compare changed results at the ranking boundary after the score transformation. Even a changed raw score may leave the order intact. The setup rounding shortcut requires the specific five-minute allowance rule. Comparing snapshots, maintaining caches and rebuilding bands still cost work, particularly with new rosters. All caches are local to one board sequence.

Run `python3 -B check.py` to validate the inputs, recompute every score from the current fields, check the arithmetic independently and compare every page with a complete sort. Additional checks cover duplicates, tied priorities, unavailable equipment and all sixteen allowances.
