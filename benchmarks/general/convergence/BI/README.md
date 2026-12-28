# Rental tool kit status

A hire shop imports a history for each tool kit and needs the current
status of every kit in input order. A pickup can be booked while the kit
is out, and an inspection report can stay open after an ordinary return.
No borrower information is needed.

Each history starts with an integer from 0 through 7. Add 1 for an active
loan, 2 for a pickup hold and 4 for an open inspection report. For example,
6 means the kit is back, with a hold and a report still open.

| Byte | Recorded event | Effect |
|---|---|---|
| 0 | Issue kit | Start a loan and consume any pickup hold |
| 1 | Ordinary return | End the loan |
| 2 | Book next pickup | Set the hold |
| 3 | Cancel pickup | Clear the hold |
| 4 | Report an issue | Open the inspection report |
| 5 | Finish inspection | Clear the report |
| 6 | Depot return | End the loan, release any hold and clear the report |

The depot event records a completed inspection and reassignment in one
transaction. Its successor is always zero. All other events leave
unmentioned flags unchanged. These rules describe recorded actions and
accept duplicates in any order. They do not enforce checkout policies.

Starting at 7, the events 3, 1, 6, 6, 2, 0, 4, 1 finish at 4. The last
issue consumes the new hold and the ordinary return leaves the report open.

## Inputs and control

`cases(seed)` generates 64 independent histories of 768 to 1,536 events
each. A history can start or end partway through a loan. The first depot
return is due after 1 to 180 loan endings. Subsequent depot returns replace
ordinary returns every 120 to 180 loans. The generator also models advance
bookings, cancellations and occasional inspection reports. These are
synthetic assumptions about a fleet with regularly scheduled servicing.

`special` searches the raw bytes for the last depot return. It then locates
the last issue and checks for a later return. Only bookings after that
issue can remain active. It resolves the report independently from the
last report and any later clearance. When no event overwrites a flag, its
starting value survives. The method uses at most seven byte searches and
constant working space per history, with linear worst-case work. It relies
on these exact event rules and would need different logic for multiple
outstanding reservations or a running balance.

Run `python3 -B check.py` with Python 3.10 or newer. The checks compare
the complete ordered answers with chronological table replay, including
empty inputs, every event sequence up to length three from every state,
long gaps, consecutive depot returns and both generated seeds.
