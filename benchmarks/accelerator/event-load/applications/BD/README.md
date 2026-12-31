# Desk demand around project reviews

A project office wants to know how long each number of desks is booked simultaneously. One tick is fifteen minutes of open office time. Workdays contain 32 ticks and workweeks contain five days. Nights and weekends are omitted.

Each team reserves two to twelve desks around a review, usually midweek. Its booking can include preparation and follow-up days. Visiting reviewers submit shorter requests around the same meeting. Some arrive early or stay late. A team can release part of its reservation when people join remotely. Releases stay within the original booking and cannot make demand negative.

The ledger follows submission order. A reservation counts from its start until its exclusive end. The result includes idle slots whenever present. Bookings measure requested capacity without enforcing a building limit or tracking individual desks. The direct method scans every slot and is intended for short calendars.
