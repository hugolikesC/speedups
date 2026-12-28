# Choosing packing batches for two conveyor belts

This application uses the `roads` interface of trial AW. Two departments
send one carton each for every order. A worker takes the front carton
from either belt at each step. A tray holds the first carton of an order
until its partner arrives, at which point both leave immediately. The
planner wants the first several batches in dispatch order whose minimum
cumulative tray charge fits a budget.

## From cartons to a grid

For n orders, each belt carries a permutation of the same n distinct
labels. Cell (i, j) represents the first i pulls from one belt and the
first j from the other. Charge one unit for the workstation plus one per
open tray at every state, including setup and completion. The open labels
are exactly the symmetric difference of the two prefix sets. One pull
moves right or down. The cheapest path therefore minimizes total occupancy
over the shift. A limit on peak tray count would be a different objective.

Two orders in matching order can open and close alternately. Their five
states cost 1 + 2 + 1 + 2 + 1 = 7. With the second belt reversed, both
orders must open before either closes, giving 1 + 2 + 3 + 2 + 1 = 9.

Each job contains 36 batches with 6 to 13 orders and 24 requests for a
maximum charge and a list length. A request returns zero-based batch
indices in dispatch order. Ordinary traffic follows a shared release
schedule with independent delays of up to four release intervals. The
planner requests short lists. During backlog recovery the belts have
independent orderings and the planner requests longer lists. Cell costs
vary together because every pull opens or closes one tray.

## Specialist and limits

A diagonal cell costing one means the two prefixes contain exactly the
same orders. Some optimum passes through that cell. To see why, separate
any pull sequence into the prefix orders followed by the remaining orders,
keeping relative order inside each group. Both belt orders remain valid.
Removing interleaved pulls of the other group can only shorten the wait
between each pair of cartons. The workstation charge stays fixed.

The specialist splits at every such boundary and uses rolling dynamic
programming within the resulting squares. It charges the initial state
once. A group of m orders with no internal boundary has at least one open
tray after each odd pull and at least two after each interior even pull.
Including the workstation, this adds at least 5m − 2 units. Groups of
one or two attain that bound. Every remaining order adds at least three
units. These bounds allow rejection above the current budget.

Budgets are processed from largest to smallest. A rejected batch cannot
qualify later. The specialist retains eligible indices and costs, filters
them at each smaller budget and resumes scanning only if more results are
needed. It restores request order and duplicate quotas at the end.

Scoring takes work proportional to the diagonal length plus the sum of
squared group sizes. Independent belt orders may leave one large square.
Large quotas can require repeated filtering of most batches. The specialist
requires the paired-carton construction. Arbitrary positive grids need
general path scoring.

Run `python3 -B check.py PATH_TO_TRIAL_PY` to compare all four methods
and check small batches by enumerating legal pull sequences.
