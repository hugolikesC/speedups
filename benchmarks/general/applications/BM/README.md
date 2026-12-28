# Component replenishment dispatch board

A factory tracks a standing work order for each component it replenishes.
The board shows the 24 orders with the highest weighted demand. An order
enters the active set when a line requests more lots and leaves when
production clears its backlog. Each score is the outstanding lot count
multiplied by a fixed service weight. Lower positional IDs win ties.

## Synthetic traffic

Each job has 4,096 orders and 48 polls. Each order initially has a one in
four chance of an open backlog of 1 to 80 lots. Service weights range from
1 through 4. Twelve frequently used components together receive about half
the activity. The other draws are uniform across all orders.

A poll has a one in sixteen chance of being empty. Otherwise it combines
24 to 64 events. For an active order, two in five draws complete up to 40
lots, capped by the outstanding balance. The other draws request 1 to 24
lots. Inactive orders receive new demand. When a component appears several
times, the poll contains just its final replacement score.

For example, with scores 12, 6, 12 and 0, the first two IDs are 0 and 2.
If one batch sets order 0 to zero and order 3 to 12, the board returns
2 and 3. An empty batch returns the same ranking.

## Manual implementation

The board accepts only the initial scores and the requested board size at
construction. Each call to `apply` takes one tuple of distinct ID and score
pairs and returns an immutable tuple of IDs after applying the whole batch.
The ranking includes zero and negative scores whenever they qualify.

A stable sort fills a sorted list of leaders plus a reserve. It can skip
zero scores when enough positive orders qualify. Otherwise it includes the
whole population. The last retained pair of negative score and ID defines
a fixed cutoff. Every order at or ahead of that cutoff stays in the list,
even when the order that originally set the cutoff moves.

For sparse changes, binary search locates removals and insertions. As long
as the list contains at least the requested number of leaders, its prefix
is exact. The board refills from all scores when necessary and tightens the
cutoff when the list exceeds twice its target size. A bulk batch can trigger
a fresh sort to limit repeated list shifts. Updates strictly below the old
last visible score cannot change the answer if all visible orders stay put.

The score array and rebuild workspace use linear space. A rebuild can take
O(n log n) work for n orders. A list insertion or removal can shift the full
reserve and visible prefix. Frequent changes near the cutoff or a board
showing most orders can favor full sorting.

Run `python3 -B check.py` with Python 3.10 or later for both seeds and extra
checks against complete, stable sorting after every batch.
