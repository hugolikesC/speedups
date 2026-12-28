# Can a department supply a rental kit by pickup?

A rental desk quotes equipment by the kit. A kit might contain four matching queue posts. A customer can allow a smaller number of complete kits, or require the entire order. The desk reports the number of kits it can offer and how many individual pieces to take from each source.

Each quote uses a morning inventory snapshot. Requests are alternatives. A quote never reserves stock for a later request, and departments have separate allocations even for shared products. Accepting several orders together would require a reservation system.

## Row and answer

All twelve fields are integers from 0 through 1,073,741,823. Positions start at zero. Times are minutes after the snapshot.

| Position | Meaning |
| --- | --- |
| 0, 1 | Department and item codes for matching the quote to its request |
| 2, 3 | Pieces per kit and kits requested, both positive |
| 4, 5 | Pieces on the shelf and the subset held for prior orders |
| 6 | Pickup deadline |
| 7, 8 | Pieces in one cleaning batch and the time it will be ready |
| 9, 10 | Pieces available from the depot and the next van arrival time |
| 11 | One allows a partial order, zero requires the whole order |

Take unheld shelf stock first, then cleaned pieces, then depot stock. Each incoming batch qualifies if ready at or before pickup. The sources contain distinct, interchangeable pieces. Assemble only whole kits. If a full order is mandatory and supply falls short, allocate nothing.

The five answer fields are kits offered, kits short, shelf pieces, cleaned pieces and depot pieces. For example, `(7, 103, 4, 3, 7, 2, 45, 2, 45, 3, 30, 1)` gives `(2, 1, 5, 2, 1)`. Five unheld pieces, two from cleaning and one from the van make two complete kits. The two remaining van pieces cannot complete the third.

## Inputs and baseline

`cases(seed)` generates two ordered streams of 512 quotes. Each of 32 departments carries three common items and four specialties. A quote draws from the common items with probability 60%. The ordinary stream requests one to five kits with 45 to 165 minutes of notice. The adverse stream keeps the same inventory and items, adds one to four kits per order and sets pickup within 30 minutes, including immediate pickup. This models larger walk-in requests with less opportunity to replenish.

Each stream is paired with an empty request tuple. `compute(row)` allocates the available pieces in priority order. The hand-written baseline `special(rows, requests)` unpacks each row directly. For partial orders it removes leftover pieces from the lowest priority source first. It returns all answers in order.

Run `python3 -B check.py` with Python 3.10 or newer. The checker uses individual piece labels as an independent reference and tests deadline equality, held stock, incomplete kits, large integer products and preservation of earlier answers.
