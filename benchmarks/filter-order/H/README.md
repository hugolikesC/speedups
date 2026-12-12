# Reservation and transport eligibility

`cases(seed)` in `cases.py` returns three triples of a name, a tuple of
three unary predicates and a nonempty list of dictionaries. Each call uses
a local `Random(seed)` to build fresh synthetic records. No decision is
precomputed. The predicates read their input and return exact booleans.
A matching row passes all three tests. Keep the original objects in input
order, including their identity.

| Batch | Rows | Predicate 0 | Predicate 1 | Predicate 2 |
| --- | ---: | --- | --- | --- |
| `h-rail` | 9,000 | Seats together | Group fare | Journey window |
| `h-rooms` | 8,500 | Occupancy limit | Usable seats | Calendar availability |
| `h-vans` | 9,000 | Cargo mass | Entrance clearance | Energy after reserve |

**Rail.** A party needs the same seats on every leg in one of eight
four-seat compartments. Each leg supplies a 32-bit availability mask.
A child pays half the adult fare rounded up to the next whole cent.
Departure and arrival must both fit inside the requested window.

**Rooms.** Staff count toward occupancy and only guests require seats.
A table may have one blocked seat. Bookings and holds mark busy half-hour
slots. Room size influences both capacity checks, so their rejection rates
overlap. With seed 7421, seating rejected 54.5% and occupancy rejected
49.4% overall. Among requests that passed seating, occupancy rejected only
1.3% while the calendar rejected 34.0%. Checking in descending order of
overall rejection, `102`, used 16,176 calls. Moving the calendar second,
`120`, used 14,914. Call counts alone cannot predict runtime.

**Vans.** Two equally sized dispatch feeds arrive in sequence. Local routes
have many parcels and short legs. Regional routes have fewer parcels and
longer legs. At the same seed the payload limit rejected 76.1% of local
requests and 0.7% of regional requests. The energy check rejected 71.8%
in the regional half. A short sample at the start can misrepresent the
rest of the feed.

## Run the checks

Use Python 3.10 or newer with the standard library.

```sh
python3 -B check.py
python3 -B check.py --seed 7421 --timings
```

The checks compare each predicate against a separate calculation, test
boundary values, verify fresh deterministic inputs and check row identity
and order under all six fixed permutations. Timing mode builds fresh
batches for each of seven rounds and shuffles the order of the six scans.
Each timed scan includes predicate selection and list construction.
Input creation and correctness checks are separate.

One local run took a median 9.19 ms for all three original-order scans
combined and 112.67 ms to generate the batches. These are synthetic
workloads. Relative costs can change with the interpreter and hardware.
No adaptive method is included or timed.
