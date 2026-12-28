# How many more room signs can the library print?

A public library print room gets a complete queue in dispatch order after each revision. It prints on sheets with four rows of two panels. A shelf label (`S`) takes one panel, a hold request slip (`H`) takes a full row and a room booking sign (`R`) takes two consecutive full rows on one sheet. Jobs stay in order. Each goes into the first suitable space after the last job, leaving any skipped panels blank.

The input is a nonnegative stock count in sheets and a nonempty tuple of byte snapshots using only these three codes. An individual snapshot can be empty. Each is a preview against the same stock. The local stream revises one dispatch run in small packets. The turnover stream replaces it with independent runs.

## Dispatch decision

Each reply gives sheets needed, free trailing panels on the last sheet, an action and a quantity. A full sheet or an empty queue has zero trailing panels.

* `refill` asks for the missing sheets to finish the current queue.
* `accept` gives the maximum extra booking signs the desk can promise without a refill. Each untouched sheet fits two signs. Four or more trailing panels fit one more.
* `close` means the queue fits but the allowance is zero.

With one sheet, `SSH` leaves two whole rows and permits one more sign. In `SHS` the hold slip skips half a row, leaving only three panels at the end. The desk must close the run to new bookings.

## From snapshots to a running layout

The direct calculation advances an absolute panel offset, including alignment gaps. The integrated version starts a weighted scan on the first queue. For each later snapshot, `bounds` finds the longest equal prefix and then the longest disjoint equal suffix. Only the intervening replacement goes to `edit`.

The eight scan states count trailing panels. Each transition charges one sheet if it must open a new one. The scanner passes the revised state into the unchanged suffix. For example, inserting a label between the signs in `RR` forces the second sign onto another sheet. Counting sheets for the replacement alone would miss that change.

A retained region can reuse a layout for a previously seen entry state. Comparing whole snapshots still costs work. Building the tables and index, copying a long replacement or encountering unfamiliar states can dominate the simple offset loop. Distant edits can put much of the original queue inside a single replacement.
