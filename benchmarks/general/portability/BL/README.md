# Bike rental availability board

Four depots quote bike availability at opening, midday and before the
last van run. Each inquiry asks for the first eligible unit in the board's
priority order. These are independent quotes. A quote does not reserve a
bike or change later answers.

## Data and matching

`cases(seed)` returns ordinary and adverse jobs. Each job contains a tuple
of offers and a tuple of integer requests. The nine integers in an offer
are the update number (0–2), unit number, model class (0–5), frame size
(0–2), current depot (0–3), handling mode, destination depot, minutes
until ready and distance ridden in kilometres.

Mode 0 means local preparation, with destination −1. Mode 1 means a van
transfer to another depot. The pickup depot is the current depot for
local offers and the destination for transfers. The desk encodes a request
as `72 * update + 18 * pickup + 3 * model + size`. For example, a midday
transfer to depot 2 of a class 3 bike in size 1 answers request 118.

`project(row)` produces the corresponding key. For every request return
the first matching zero-based index in the entire offer tuple, or −1 for
a miss. Out-of-range requests also miss. Preserve repeats and caller order.
A unit can appear in several updates. Only offers from the requested
update qualify.

## Generated traffic and baseline

The generator models a fleet of 360 bikes. Units out for hire return
before the next update and transferred bikes change depots. The board
orders opening offers by lowest mileage, then shortest wait. Midday
reverses those priorities. The last update prefers local handling, then
shortest wait and lowest mileage. Unit number breaks remaining ties.

Each desk batch begins with an electric-bike waiting list inquiry.
Electric bikes are still charging at opening. Ordinary traffic includes
20–24 inquiries per update across all classes. In the adverse case a
tour has reserved the electric fleet all day, while most of a smaller
batch of 5–9 inquiries per update targets that class. The offers and
inquiries are generated separately.

`special(rows, requests)` allocates 216 slots per call. Scanning backwards
lets an earlier offer overwrite every later match. The work is linear in
offers plus requests and the fixed table size. This approach relies on a
small bounded catalogue and an already ordered board. Live allocations,
cancellations and rescheduling would need fresh availability data.

Run `python3 -B check.py` here with Python 3.10 or later. The reference
decodes each request and searches the original fields from the front.
