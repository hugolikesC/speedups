# Live club standings for a cycling cup

A public display lists the top 20 clubs in a cycling cup run across multiple venues. A results feed supplies replacement point totals. A correction can lower a club’s score. Ties go to the smaller registration ID, which is the club’s position in the initial score tuple.

## Data and use

`cases(seed)` generates 2,400 clubs with eight completed rounds. Each round awards an integer from 0 through 20. The first of 48 refreshes opens the display before new results arrive. Each subsequent refresh reports zero to five clubs. When prior results are available, each entry has a 15% chance of revising one of them. Each replacement is the eight-round total plus the latest ninth-round award.

Create the board with `special(initial, k)`. Call `apply(batch)` with a tuple of distinct club IDs paired with their new totals. The reply is the complete ordered tuple of leading IDs, even on an empty refresh.

For example, suppose the first five totals are 96, 99, 97, 97 and 93, with all other totals lower. The first three IDs are `(1, 2, 3)`. The batch `((4, 98), (1, 97))` changes the reply to `(4, 1, 2)`. Three clubs share 97 points and only two of them fit.

## How the board works

Keep all current scores and a sorted list of the leaders plus one reserve place per four displayed places, rounding up. Cup totals fit in a byte. During selection, search the packed scores in descending point order. Searching left to right within a score gives increasing IDs. Negative or wider totals use heap selection. When the list would cover at least a quarter of all clubs, use a stable full sort.

Rank keys pair the negated score with the ID. During a batch, hold the old list’s last key fixed. Use binary search to remove a club if its old key qualified and insert it if its new key qualifies. If the list contains every club, keep them all. Every untracked club still ranks behind the retained list. If fewer than k remain, select afresh. Otherwise trim surplus entries. The previous reply remains valid if no changed key reached the old display boundary before or after replacement.

Inserting into a list can move many entries. Large batches use fresh selection when the estimated number of shifts exceeds the input length times its bit length. Repeated demotions can also exhaust the reserve. The roster and tie rule stay fixed throughout.

Run `python3 -B check.py` with Python 3.10 or later. It compares every reply with a stable full sort and checks saved replies and independent boards.
