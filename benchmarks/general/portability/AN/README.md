# First depot scan for a parcel

A delivery desk needs the first scan of a parcel to check how long it has
been at the depot. A later loading or hold scan must not replace the intake
record. A manifest can also mention a parcel that has yet to arrive.

Each job contains one immutable ledger and a tuple of requested parcel
numbers. Each record holds four integers in order.

| Field | Meaning |
|---|---|
| Elapsed seconds | Time since the shift began |
| Parcel number | Nine-digit synthetic label printed on the package |
| Event | 0 for intake, 1 for loading, 2 for a hold |
| Route | Provisional delivery route from 1 through 36 |

The generated ledger is chronological, with parcel number breaking time
ties. The supplied row order defines the answer even for equal timestamps.
`project(row)` reads the parcel number. Return the first zero-based row
index for every request in order, including repeated requests. Return −1
when a label has no record. This locates the earliest recorded scan in the
snapshot. It does not establish the parcel's history before the snapshot.

## Inputs

Both batches use the same shift. Between 600 and 680 parcels arrive in
the first six hours. Each receives a handling scan 10 to just under 120
minutes later. Five to eight parcels are held. Another 16 are on the
manifest with no depot scans yet.

* **Ordinary** models an exception desk with open tickets for the held
  parcels and one missing parcel. It checks the roster once and revisits
  individual tickets for a total of 64 inquiries.
* **Adverse** reconciles 64 distinct labels from the latest 48 intakes
  and the 16 pending arrivals. Many matches occur late and some inquiries
  require proving absence.

## Baseline and checks

`special` builds a set of outstanding parcel numbers for this batch. It
scans forward, recording the first index for each requested parcel and
removing that number from the set. It can stop when the set is empty.
Replaying the requests restores order and duplicates. The baseline has
the whole request batch available and retains no index between calls.
For N rows, R requests and U distinct requests, expected work is O(N + R)
with ordinary integer hashing and O(U) extra storage beyond the output.
A missing parcel forces a full scan.

Run `python3 -B check.py` in this directory. It compares ordered answers
and their exact types with a separate search per request on both seeds,
then checks tied scans, missing labels, incomplete history and index bounds.
