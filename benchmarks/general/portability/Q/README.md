# Daily release plans for a cutting shop

Eight plate profiles each have one order per day. For each order the planner decides how much to ship from finished stock, cut locally, buy from a supplier or carry as backlog. Inventory and machine windows are already allocated to the order. The stream contains independent decisions in calendar order. The planner does not transfer spare material or time between orders.

## Row and answer

Each row is a tuple of ten nonnegative integers within the signed 31-bit range.

| Index | Meaning |
| --- | --- |
| 0 | Day, starting at 1 |
| 1 | Plate profile number |
| 2 | Pieces ordered |
| 3 | Finished pieces available |
| 4 | Blanks on hand, one per piece |
| 5 | Machine setup in minutes |
| 6 | Cutting time in seconds per piece, strictly positive |
| 7 | Regular machine time in minutes |
| 8 | Authorized overtime in 15-minute blocks |
| 9 | Supplier capacity in pieces |

The answer is a tuple of finished pieces used, pieces cut, overtime blocks charged, pieces bought and pieces backordered. Counts use whole pieces. Consume stock first, then maximize local production subject to blanks and machine time. Setup consumes time only if at least one piece is cut. Charge the smallest number of overtime blocks that covers the work. Use the supplier for remaining demand up to its limit. This policy fixes the order of fulfillment and does not optimize prices.

For example, an order of 20 pieces has four ready and 12 blanks. Setup takes ten minutes, and each cut takes two minutes. Cutting all 12 takes 34 minutes including setup. With 25 regular minutes, one authorized overtime block and three supplier slots, the answer is (4, 12, 1, 3, 1).

## Inputs and checks

Each seed generates two schedules of 240 rows with empty request tuples. The ordinary schedule uses half-lot increments. A full lot ranges from 24 to 108 pieces depending on the profile and takes about 45 minutes of cutting. Regular windows range from 30 to 90 minutes. On days 21 through 23 and 27 through 30 the adverse schedule adds two to four full lots and a possible partial lot to each order. All resource allocations stay identical across the paired schedules.

`compute` plans one order by checking the time required for the available blanks. The batch baseline `special` unpacks each row in one pass and calculates capacity from total authorized time. Both return the actual replies in order when applied to a stream. Run `python3 -B check.py` with Python 3.10 or later. The checks schedule pieces individually as overtime becomes available and cover setup limits, rounding, exhausted stock and large integer arithmetic.
