# Direct fares from a transit terminal

A fare display serves one origin, travel window and adult ticket class.
Each offer gives the fare in cents, scheduled journey time in minutes,
route number and destination stop code, in that order. The published
list is sorted by those fields. The first offer for a stop therefore
selects the lowest fare, then the shortest trip, then the lowest route
number. All listed offers are eligible.

Each request is a destination code. Return the first matching zero-based
row index, or −1 if no direct ride is listed. Preserve request order and
repetitions. For example, if routes 101 and 102 both charge 175 cents to
the same stop, the shorter journey appears first even if it uses route 102.

## Inputs

Eight corridors each have four routes. They share five stops per corridor
before each route continues to 15 distinct stops. This gives 640 offers for
520 destinations. Each route starts at 150 to 225 cents in 25-cent steps.
The fare increases by 50 cents after every five stops. Each leg takes two
to five minutes. A local seeded generator varies fares, times and requests.

Both jobs use the same fare list and 64 requests in shuffled order.

- Ordinary commuter traffic concentrates 63 lookups on three shared stops
  and three branch terminals. One destination requires a transfer.
- The adverse citywide batch requests 56 distinct directly served stops
  and eight distinct destinations requiring transfers.

## Baseline and checks

The stop code is a raw field. The baseline builds a dictionary in reverse
row order so that earlier offers overwrite later ones. It then looks up
every request and discards the dictionary. For N offers, Q requests and
U distinct destinations, expected work is O(N + Q) with O(U) temporary
space plus the answer. Setup covers the entire list even for a single
popular destination. Input ordering is supplied by the fare publisher.
The lookup handles neither connections nor changing eligibility.

Run `python3 -B check.py` here with Python 3.10 or later. The checks compare
every answer with a forward scan for seeds 1 and 2 and test ties, signed
stop codes, boundary indices, repeated requests and absent destinations.
