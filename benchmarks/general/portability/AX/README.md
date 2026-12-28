# First tote label for a manufacturing order

A shop prints one label per tote at each released routing step. A planner
uses the traveler number to find the start of the original print run.
A correction adds a new record. The search still returns the earliest
matching record, even when a later label corrects its quantity.

Rows follow print order. Each row is a tuple of six integers with fields
(order number, step, part number, tote number, printed pieces, revision).
Order numbers are positive and at most six digits. Steps use two digits.
Revision 0 is the original and revision 1 is a reprint. The traveler
number is 100 times the order number plus the step. For example, order
123456 at step 20 has traveler number 12345620. It identifies the operation
across all its totes and revisions.

`cases(seed)` returns two immutable log and request pairs. Each order has
two or three released steps, starting at 10 and increasing by 10. Totes
hold 24 pieces except for the last, which can hold 1 to 24. For each
hundred original labels, one printed quantity is off by one piece.
Reconciliation appends the corrected labels after the original runs.

* Ordinary production covers 20–26 orders with 14–22 totes per step.
  One eighth of requests, rounded down, check an unreleased next step.
* The adverse case covers 160–192 short orders with one or two totes per
  step. Half of requests, rounded down, check an unreleased next step.

Each batch has 48–64 traveler numbers sampled with replacement from the
released and pending groups. `project(row)` returns the traveler number.
`special(rows, requests)` builds a local dictionary while scanning the log.
It skips consecutive repeats of the same order and step and retains the
first index when a traveler reappears. It returns a tuple of zero-based
indices in request order, including duplicates, with −1 for every miss.

For N rows, Q requests and U distinct travelers, the baseline takes
O(N + Q) expected time and O(U) temporary space plus the output. It
rebuilds the dictionary each call. A full scan can be wasteful for a few
early matches. Counting reprints as additional pieces would overstate inventory.

Run `python3 -B check.py` from this directory with Python 3.10 or later.
