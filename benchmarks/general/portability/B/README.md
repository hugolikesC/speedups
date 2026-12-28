# Choosing product photos for a catalog proof

A layout editor needs a thumbnail for each product placement. The photo desk supplies one ordered catalog from independent departments. Return the zero-based index of the first matching photo for each placement, or −1 if photography is pending. Repeated placements keep their positions in the answer.

## Inputs

`cases(seed)` builds a synthetic stock roster using a local seeded random generator. Both proofs use the same immutable photo snapshot. Each row has six integer fields in this order.

| Field | Meaning |
| --- | --- |
| Department | Department number |
| File | Local file number, starting again in each department |
| Stock | Global eight-digit product number printed on the layout |
| View | Main photo 0 or detail photo 1 |
| Width | Image width in pixels |
| Height | Image height in pixels |

`project(row)` reads the stock number. The catalog already sets editorial precedence. Resolution, file numbers and view labels never override row order. A stock number can recur in nonadjacent rows.

Each of 36 departments supplies 8 to 16 products. Each has a main photo. Section openers always have a detail photo, and other products can have one too.

* The ordinary proof draws one product per department, places three featured products twice more each, and includes two products awaiting photography. Its 44 placements are in page order.
* The adverse proof covers just the opening department. It repeats two products in prominent positions and includes one pending listing. The available photos occur near the start of the catalog. The missing listing requires checking the whole snapshot.

## Baseline and checks

`special(rows, requests)` builds a set of requested numbers and scans the rows in order. It records the first index for each match and removes that number from the set. It stops if the set empties, then reconstructs the complete ordered tuple. Each call builds its own tables. Extra storage scales with the number of distinct requests plus the output. Short proofs still pay for setup, and a missing product prevents early termination.

Run `python3 -B check.py` with Python 3.10 or later. It compares the returned indices with an independent scan per placement, checks exact types and input bounds, and exercises missing numbers, first and last positions, reordered photos and repeated requests.
