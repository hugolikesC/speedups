# Store price status pages

An online apparel store exports one sheet per style. The sheet always has four colours and six sizes, even for styles with a smaller range. Each cell points to the complete current price record. A missing cell means the store never listed that combination. A paused listing still has a record and a price.

## Data and lookup

Each record is a tuple of seven integers in this order.

| Field | Meaning |
| --- | --- |
| Revision | Increasing publication number. Rows arrive newest first. |
| Style | Four-digit product style number |
| Colour | Option 1 through 4 |
| Size | Option 1 through 6 |
| Regular price | Positive cents |
| Selling price | Positive cents after any markdown |
| Live | 1 for published, 0 for paused |

The numeric SKU consists of the style digits followed by the colour and size digits. For example, SKU 482112 means style 4821, colour 1, size 2. `project(row)` forms this integer. For each requested SKU, return the zero-based index of its first record, or −1 on a miss. Keep every result in request order, including duplicates. If the newest record is paused, an older published price cannot replace it.

## Generated exports

`cases(seed)` builds a synthetic ledger for 32 styles. It publishes full snapshots at launch and after changes in listing status or markdown. Markdown rates are 0, 10, 20 or 30 percent. Selling prices round to the nearest cent with halves rounded up. The page template generates the requests independently of which records exist.

* The ordinary export covers one current style with 24 cells. At least one colour comes only in the four core sizes.
* The adverse export covers four legacy styles on the same ledger. Each came in two colours and four sizes. The 96 cells include 64 misses. All their revisions predate the current collection.

The ledger contains 744 to 992 rows. Even the larger export has at most 95,232 row comparisons under a full scan for each cell.

## Handwritten baseline

`special(rows, requests)` extracts the requested style numbers, scans the ledger once and keeps the first index of each SKU in those styles. It then reads that dictionary in page order. All setup happens per call. Expected work is linear in rows plus requests under ordinary set and dictionary costs. The index stores up to 24 entries per requested style. The method depends on single-digit option codes and the supplied ordering. It does not handle scheduled price changes or reconstruct partial records.

Run `python3 -B check.py` in this directory with Python 3.10 or newer. Checks use a separate scan that decodes each requested SKU, compares all three fields and stops at the first matching row.
