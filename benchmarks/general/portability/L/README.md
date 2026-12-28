# First dispatch on a warehouse route

A receiving clerk opens the first ledger line for the operating day and direction printed on each booking form. A load may have several product lines. Several loads may run the same route. The result is the zero-based index of the first matching line, or −1 for an absent route. Return one index per request in the supplied order, including repeats.

## Ledger and tickets

Each row contains six integers in order.

1. Dispatch minute measured from midnight at the start of the first calendar day
2. Dispatch number
3. Sending site
4. Receiving site
5. Product number
6. Cartons on this line

The operating day starts at 04:00 on a fixed 1,440-minute clock. Day one covers minutes 240 through 1,679 inclusive. Sites have distinct numeric codes from 1 through 99. A ticket packs the day followed by two decimal digits for each site. Ticket 10304 means day one, site 3 to site 4. A dispatch at minute 1,680 on the same route belongs to ticket 20304.

## Generated work

`cases(seed)` creates eight operating days with twelve hub transfers per day. Each load has three to seven product lines. Site 1 serves nine branches in both directions. The audit samples every third booking, starting with the first each day. A canceled branch transfer on day four leaves a ticket without a dispatch.

The adverse ledger keeps all routine activity and adds 36 direct branch transfers on day seven and 44 on day eight. The audit queue gains every other diverted booking. Lines sort by dispatch minute and then dispatch number. Tickets come from bookings in review order. The clock ignores time zones, and the data models dispatches only.

## Baseline and checks

`special` builds a fresh dictionary of the first index per ticket. Adjacent lines with identical minute and route need only one projection. Later occurrences cannot replace the first index. Expected work is linear in lines plus requests, with one dictionary entry per distinct ticket. The index still costs a pass over the whole ledger for a single nonempty request.

Run `python3 -B -bb check.py` with Python 3.10+ and the standard library. A separate scan decodes each ticket and derives the day from the calendar date and clock. Checks cover both seeds, row types, repeated and missing tickets, reversed input order, midnight and the operating day boundary.
