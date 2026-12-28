# Preview the first parcel in each sorting lane

A depot dashboard shows the oldest waiting parcel for each physical sorting
lane. The main panel and a second view of rush lanes read one snapshot.
A lookup returns a zero-based **row index**, or −1 for an empty or unknown
lane. Looking up a parcel does not remove it. Repeated lane numbers must
return the same index, in request order.

## Routing rules

Rows are immutable tuples in arrival order. The six integers are a parcel
ticket, processing mode, route, booked priority, latest priority revision
and whole minutes until the scheduled departure. The ticket is a reference
for staff and has no bearing on row order. Priority 0 means standard and
1 means rush. Revision −1 keeps the booking. A revision of 0 or 1 replaces
it. The departure cutoff then takes precedence over either value.

| Mode | Route | Standard lane | Rush lane | Automatic rush |
|---|---|---|---|---|
| 0, van delivery | 0 through 7 | 1 + twice the route | Next lane | 15 minutes or less |
| 1, locker refill | 0 through 3 | 17 + twice the route | Next lane | 30 minutes or less |
| 2, counter pickup | −1 | 25 | 25 | No departure |

Minutes are nonnegative for departing parcels and −1 for counter pickup.
For example, a van parcel on route 0 booked as rush and revised to standard
belongs in lane 1 with 16 minutes left. At 15 minutes it goes to lane 2.
A new revision or a change in remaining time requires a new snapshot.

## Generated jobs

Each job requests all 25 lanes in a shuffled order followed by the 12 rush
lanes. Both use local seeded draws. One booking in five is rush in
expectation and each booking has a one-in-eight chance of a priority change.

* The ordinary snapshot mixes 720 to 960 van, locker and counter parcels.
  One van route has already cleared its backlog, leaving both lanes empty.
* The adverse snapshot starts with 1,100 to 1,400 van parcels from a late
  trailer. All have at most 15 minutes left, leaving every standard van lane
  empty. The next 150 to 250 parcels are for lockers and the last 12 to 36
  are for counter pickup. Several first matches lie deep in the queue.

## Baseline and limits

The reference scans forward for each requested lane. The handwritten
baseline builds a fresh 26-entry array, with position zero unused. It walks
the rows backwards, overwriting each lane's index so the earliest arrival
wins. It then reads the array in request order. For n parcels and q requests
this takes O(n + q) work and constant auxiliary space beyond the answers.
The fixed lane layout permits direct indexing. The baseline always visits
every row, even if all requested parcels are near the front.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare
complete answers and exact types against independent lane tables and
forward searches. They include both seeds, cutoff boundaries, reversed
arrival order, missing lanes, duplicates and a final-row match.
