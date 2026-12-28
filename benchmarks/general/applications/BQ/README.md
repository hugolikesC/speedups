# Grocery shelf replenishment rounds

A grocery store assigns a fixed number of picking shelves to each
replenishment round. A shelf's score is the number of units missing from
its target fill. A larger gap comes first. Equal gaps go in ascending
shelf ID order. The queue always has k entries, even if some shelves
only need a stock check.

`cases(seed)` returns one job containing initial scores, k and a tuple
of update batches. A shelf ID is its zero-based position in the initial
tuple. Each pair in a batch replaces one score. Apply the entire batch
before returning the ordered tuple of k IDs.

For example, suppose the first five scores are 9, 4, 9, 0 and 7 and the
rest are zero. With k equal to three, an empty request returns (0, 2, 4).
Setting shelf 3 to 9, shelf 0 to 1 and shelf 1 to 9 returns (1, 2, 3).

## Traffic

The synthetic store has 2,048–2,816 shelves with targets of one to eight
six-unit cases. A round covers 48–96 shelves. Stockroom deliveries reduce
gaps before each of 20 picking waves. Shelves at least half empty are
more likely to receive cases. Picks remove up to five available units.
These inventory changes are independent of the displayed queue.

Every fourth wave sends a complete snapshot, including unchanged scores.
The other waves send only changed scores. Two extra terminal refreshes
send empty batches. Both refreshes require a complete reply.

## Manual implementation

Call `special(initial, k)` once and `apply(batch)` on the returned object
for each request. For short queues and scores in 0–255, the object keeps
one byte per shelf and an upper bound on the largest score seen. It
searches for equal bytes from that bound down, visiting matches from
left to right. The first k matches give both the score order and the
required tie order. A stale upper bound can add unsuccessful searches.

A queue longer than a quarter of the catalog uses a stable full sort.
The same fallback supports signed and larger scores. If a replacement
first exceeds the byte range during a batch, the object converts the
current scores to a list and finishes that batch in order. An empty
request can reuse the last immutable reply.

For n shelves and m replacements, setup takes linear time and space.
The compact path uses m updates and at most one scan of n bytes per
score level visited, plus k output entries. The sorting path takes
O(m + n log n) worst-case work per changed batch. The crossover rule
is a heuristic.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare
every reply with a fresh stable sort, including ties, full replacements,
integer extremes, empty requests, interleaved clients and saved results.
