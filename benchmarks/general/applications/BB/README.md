# Factory work order release board

A planner receives a complete tab-separated export of the week's work orders after each review. The board shows counts by release status and lets the planner jump to the first and last material holds. Jobs stay in scheduled order.

Each row contains an order number, day, start minute, machine number, part number, quantity and status. A tab introduces the final letter and a line feed ends the row. Status letters P, R, H and D mean planned, released, held and deferred.

## Snapshots

A local seeded generator creates five production days with 232 to 288 orders per day. The initial export is followed by five snapshots for each day. Two opening reviews adjust the first orders. A midday refresh may add a hold or leave the export unchanged. Two closing reviews release, hold or defer late orders. All 26 snapshots contain the complete week and carry no edit positions.

## Exact summary

For any byte string, count each literal three-byte marker consisting of a tab, a recognized letter and a line feed. Other bytes have no meaning. An unterminated marker contributes nothing until its remaining bytes arrive. This is a marker scan, so it does not validate the other fields or normalize line endings.

The answer contains six fields in order.

1. Total byte length
2. First two bytes, or all available bytes if shorter
3. Last two bytes under the same rule
4. Counts in P, R, H, D order
5. Zero-based byte offset of the tab introducing the first hold
6. Corresponding offset of the last hold

Both offsets are −1 when no hold occurs. For example, joining `b"5\tH"` and `b"\n6\tR\n"` gives one held and one released order. Both hold offsets are 1.

To merge two summaries, inspect the last two bytes on the left followed by the first two on the right. Every complete marker in those bytes crosses the join. Add its contribution once and shift the right offsets by the left length. The resulting summary describes the concatenation for any split, so merging is associative.

## Manual implementation

The online scanner caches counts for 4,096-byte pages. A page owns each marker whose final byte lies in it. Including up to two preceding bytes in the comparison and scan captures those markers exactly once. On a length change it rebuilds the cache. It searches the current bytes directly for the two hold offsets.

Storage is linear in the current snapshot size. Every update still compares or scans the full input. Widely scattered changes can require recounting every page. The summary itself takes constant space.

Run `python3 -B check.py` with Python 3.10 or later to check both seeds, binary and partial inputs, page boundaries, merge order, independent instances and retained answers.
