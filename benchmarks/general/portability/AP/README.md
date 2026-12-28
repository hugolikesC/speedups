# Finding outstanding rental equipment

A return desk uses a receipt to open the first inventory line still out on
that agreement. A kit can include several units, some already checked in.
The desk reads a fixed snapshot. Looking up a unit does not check it in.

Each row is `(asset_tag, issuing_depot, local_serial, state)`. Asset tags
identify individual units. Receipt numbers are unique within an issuing
depot over the period covered. State 0 means ready, 1 means on hire and 2
means awaiting inspection. Returned units keep their last receipt details.

A printed receipt combines a two-digit depot (10 through 99) with a five-digit
serial (1 through 99999, padded on the left with zeros). For example, depot
10 and serial 7 give code 1000007. Only state 1 projects to that code.
Other rows project to zero. A zero query therefore finds the first unit
without an open rental. Negative codes have no match.

For each requested integer, return the first matching zero-based position
in **input order**, or −1 if absent. Preserve duplicate queries. The result
is a tuple of positions, independent of the numerical order of asset tags.

## Workloads

Both batches use the same generated register of 1,500 units, 300 per depot.
Six of each depot's 24 latest receipts still have two to four units on hire.
Some of those receipts also have a unit awaiting inspection. Older idle
units fill the rest of the register. Asset order is independent of issue
order. The generator draws requests from receipt slips.

* Ordinary intake mixes 54 unit slips from outstanding kits with six
  receipts already settled. Several slips can belong to one kit.
* The adverse reconciliation batch includes 54 distinct settled receipts
  and six distinct open ones. Most requested numbers still occur on
  inventory lines, but no longer identify outstanding units.

## Baseline and limits

`special` builds a fresh dictionary from open receipts to first positions
with `setdefault`. It scans for the first inactive unit only if zero is
requested. For N units, Q requests and K distinct open receipts, expected
work is O(N + Q) with O(K) auxiliary storage plus the output. Setup still
reads every row. The directory cannot answer questions about later returns
or list every item in a kit.

Run `python3 -B check.py` from this directory on Python 3.10 or newer.
It compares both seeds with a separate printed-code calculation and a
linear scan, including duplicate codes, missing receipts and status changes
across independent snapshots.
