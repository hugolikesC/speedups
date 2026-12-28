# Rental kit records at the end of a reporting period

A lending desk checks which kits are out, whether someone has reserved
the next loan and which kits need their contents checked. Each history
starts with one kit's recorded status and contains confirmed events in
arrival order. The output is the final status byte of each kit in input
order. The ledger records decisions already made by the desk. It does
not decide whether to authorize a checkout.

The low two bits hold the loan stage. Zero means in, one means out and
two or three mean out with one or two renewals. Bit 2 marks a pending
reservation and bit 3 a missing part. The upper four bits count checkouts
since the last successful parts check, with 15 meaning 15 or more.

| Code | Event | Effect |
| --- | --- | --- |
| 0 | Checkout | Start a fresh loan, consume the reservation and increment the capped use count |
| 1 | Check-in | Clear the loan stage |
| 2 | Renewal | Advance an active loan by one stage, up to three |
| 3 | Reservation | Set the reservation flag |
| 4 | Cancellation | Clear the reservation flag |
| 5 | Missing part | Set the missing-part flag |
| 6 | Parts check passed | Clear the missing-part flag and use count |

All other fields stay unchanged. For example, starting at zero, events
3, 0, 2, 3, 5, 1 leave the kit in, reserved again and missing a part
after one checkout. The final byte is 16 + 4 + 8 = 28.

## Inputs and specialist

Each seed produces 48 synthetic histories of 800 to 1,699 events. Kits
start in stock with varying use counts and possible reservations. Loan
cycles include optional bookings, cancellations and up to two renewals.
The generator schedules a parts check after 15 checkouts or a missing-part
report. The reporting cutoff can interrupt any cycle.

The specialist searches the raw bytes for the last checkout. A later
check-in ends the loan. Otherwise the renewal count advances its stage.
Only reservations and cancellations since that checkout matter. The last
parts check independently bounds the search for missing parts and the
checkout count. If either boundary is absent, the corresponding fields
start at their initial values and use events from the beginning. Even
unusual event orders follow the table, including repeated notifications.

The searches use constant extra space per history beyond the output and
can scan a history several times in the worst case. The shortcut depends
on these specific field rules. A rule that made renewal conditional on
the reservation flag would require knowing that flag at each renewal.

Run `python3 -B check.py` with Python 3.10 or later to check the table,
both seeds and edge histories against chronological replay.
