# Warehouse top movers

`workload.cases(seed)["warehouse-movers"]` returns `((initial, k), requests)`.
Each ID is a storage location for one SKU. Its score counts outbound pallets
since the start of its aisle's selling campaign. The top k list guides
placement near dispatch. Campaigns start and end independently across aisles.

There are 12–16 aisles of 512 locations, 32–80 winners and 76–92 waves.
One popular SKU per block of 16 starts with 40–60 pallets, the rest with
0–39. Shipment waves contain 40–240 picks of 1–3 pallets each. A pick
selects uniformly among popular SKUs with probability 1/4 and among all
SKUs otherwise. Waves divisible by ten, starting at zero, skip shipments.
On wave 9–13 and every 10–15 waves thereafter, one previously unreset aisle
starts a new campaign at zero before any picks. Writes to the same SKU are
combined into a single final count. A wave with no activity is an empty poll.

## Query and example

`special((initial, k))` makes an independent engine. Each call commits a
tuple of distinct `(id, new_score)` writes, then returns the first k IDs by
descending score and ascending ID. IDs start at zero.

```python
from workload import special

board = special(((10, 9, 8, 7), 2))
assert board.apply(()) == (0, 1)
assert board.apply(((0, 8), (3, 10))) == (3, 1)
assert board.apply(((3, 0),)) == (1, 0)  # ID 0 wins the tie with ID 2
```

## Specialist

Keep a pool of all IDs ranked at least as high as a fixed score and ID
pair. Initially the pair is the last of the best
`r = min(N, k + ceil(k/2))` entries. The pair stays fixed even if that ID
changes score. Only writes crossing the boundary can change membership.
While at least k IDs remain, every outsider ranks below all winners.
A batch changing only scores strictly below the previous kth score leaves
the reply valid. Otherwise, sorting the pool by ID and then stably by
descending score gives the exact order.

Growth cannot shrink the pool. Above 2k entries, retain its best r and
reset the boundary. Below k entries after a drop, refill from all scores.
When N is at least 4r, the rth largest score among every fourth ID gives
a safe lower bound for the refill. The sample alone supplies r qualifying
IDs. Include all ties before ranking.

For b writes, checking changes costs O(1 + b) with ordinary set operations.
Ranking p candidates costs O(p log(p + 1)), where p is at most
`min(N, 2k + b)`. Construction and refills cost O(N log(N + 1)) in the
worst case. Tied or unevenly distributed scores can defeat filtering,
and repeated large drops can force repeated refills. Space is O(N) per
engine, including temporary storage. Saved replies are immutable.

## Replay

From this directory run `python3 -B check.py` with CPython 3.10 or newer.
The checks compare every reply against a full ranking on seeds 1 and 2,
boundary cases and synthetic stress batches. They also check interleaved
engines and saved replies after the engines are released.
