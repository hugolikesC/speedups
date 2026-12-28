# Best delivery turns in a harbour game

A tabletop game designer reviews recorded turns under different market
rules. Each view applies all edits to the market, then ranks the supplied
turn history under that board. The result lists the eight best zero-based
positions in descending points, with earlier positions winning ties.
Two identical deliveries at different positions can both appear.

## Pieces and scoring

An integer records the pieces played on one turn. Bits 0 through 23
represent distinct cargo tiles in six families of four consecutive bits.
A delivery contains one to eight tiles. Exactly one of bits 24 through 29
represents its destination seal for port 0 through 5. No other bits are set.

Each cargo tile pays three coins. The board has eighteen integer fields.

* `order0` through `order5` select a family numbered 1 through 6 at each
  port. Zero suspends that port's bonus.
* `quota0` through `quota5` require one to four matching tiles.
* `award1` through `award6` pay one to five extra coins once per qualifying
  shipment. Ports requesting the same family share its award.

The score reads the quota only when some cargo matches the order. Only
a qualifying delivery reads the award. Every four coins become one point,
with the remainder discarded on that turn. A seven-tile delivery earning
three bonus coins ties an eight-tile delivery without a bonus at six
points. The earlier turn wins even if its shipment is smaller.

## Histories

Both sessions have 28 views. The ordinary session starts with 112 turns
and usually appends four to ten more. Six starter shipments and six
established trade routes recur among individually drawn cargo sets.
The designer can revise orders, change a shared award or review the same
history again. The adverse session switches tables, replaces the board
and shows fresh late-game histories of 144 to 224 turns. Most shipments
are distinct, and nearly full holds put many turns in contention.

## Ranking shortcut

The specialist groups **positions** by cargo count and processes the
largest shipments first. It keeps each port's current tile mask, quota
and award. Revisions to suspended rules remain stored for reactivation.
Let B be the largest active award, or zero when all orders are suspended.
A shipment of size s can earn only between `(3*s) // 4` and
`(3*s + B) // 4` points. Three consequences reduce the work.

1. If both bounds agree, checking the contract cannot change the points.
2. Within a size group, positions arrive in increasing order. Once enough
   of them achieve the upper bound to fill every remaining place, all
   later positions in that group lose even on a tie.
3. Emit a point total once it strictly exceeds the maximum for all
   smaller groups. Sort its collected positions before emitting.
   This preserves ties across sizes. Stop when eight places are filled.

An exact prefix comparison allows the position groups to grow with an
appended history. Reorders, deletions and changed prefixes trigger a
rebuild. If the effective rules are unchanged and every new turn can at
most tie the old eighth score, the previous answer stands. All appended
positions still enter the groups for later revisions.

A general runtime could combine a cheap immutable grouping key with
bounds on a calculation and a monotone final conversion. Equal converted
bounds permit skipping dependent reads, and a strict bound below the
ranking cutoff permits skipping whole groups. This requires proven bounds.
A full prefix comparison still examines old data. Loose bounds or many
near-ties can require testing almost every turn. The index holds one
position per occurrence and lasts for one call.

Run `python3 -B check.py` without arguments. It compares fresh scoring
and stable sorting on both seeds, checks the coin tally tile by tile,
and exercises repeated turns, rule reactivation, cross-size ties, reordered
histories, maximum frame size and retained results.
