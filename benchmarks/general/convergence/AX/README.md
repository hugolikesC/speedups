# Board game lending records

A lending desk needs the current location of each game kit, whether a
missing piece ticket is open and how many loans have occurred since the
last full piece count. At 20 loans the kit is due for a count, so the
tally saturates at 20. Each history starts at its own saved snapshot.

The state number is `8 * tally + 4 * ticket + location`. The ticket is
0 or 1. The four locations are shelf (0), on loan (1), returns cart (2)
and inspection bench (3). The table has 168 states and eight event codes.

| Code | Recorded action | Effect |
| --- | --- | --- |
| 0 | Shelved | Set location to shelf |
| 1 | Checked out | Set location to on loan and increment the capped tally |
| 2 | Returned | Set location to returns cart |
| 3 | Sent for inspection | Set location to bench |
| 4 | Full count, complete | Clear ticket and zero tally |
| 5 | Full count, piece missing | Open ticket and zero tally |
| 6 | Ticket resolved | Clear ticket |
| 7 | Piece reported missing | Open ticket |

An event leaves every unlisted field unchanged. These are recorded actions.
Each checkout counts even if an earlier return scan was omitted. A count
does not move a kit. For example, state 152 is a shelved kit with 19 loans
and no ticket. Events `1, 7, 2, 3, 5` leave it at the bench with an open
ticket and zero loans since the count. Its answer is 7.

## Inputs

`cases(seed)` mixes 40 recent histories of 0–11 events, 32 seasonal
histories of 60–480 events and 24 older histories of 1,600–3,600 events.
Initial locations favor the shelf and active loans. The synthetic desk
usually shelves returned kits, sometimes lends them straight from the
cart, and sends kits for inspection after reports, at the loan limit or
for a spot check. Histories may end at any point in that process.

## Final state

`special(label, table, histories)` returns one integer per history in order.
It replays fewer than 32 events directly. For longer streams it finds the
latest full count, counts later checkouts, and finds the latest ticket
update including the count itself. The last location scan supplies the
location. Each field keeps its starting value until an event changes it.

The specialist assumes this exact event encoding and table. It handles
arbitrary event order, empty streams and empty batches. Searching for
absent events can scan an entire history. With H histories and N events,
worst-case work is O(H + N) with O(H) output storage and constant scratch
space per history. The result cannot recover loan counts beyond the cap
or distinguish individual missing pieces.

Run `python3 -B check.py` with Python 3.10 or later in this directory.
