# City library returns and reservations

A city library runs a shared reading programme with 48 titles at four branches. At the central returns desk, staff can preview when any copy on a tray would be ready if they dispatched it next. A reservation sends the next available copy to a pickup desk. Otherwise the book goes back to its home branch for shelving.

Each preview is independent. Two copies can satisfy the same pending request in separate previews. Neither preview consumes the request or adds a book to the queue. The data describe synthetic operations and contain no borrower records.

## Inputs and answers

A copy code is four times the title number plus its home branch. Titles run from 0 to 47 and branches from 0 to 3. Identical codes can appear at multiple positions. Each frame replaces the specified field values, then requests an answer for every current tray position in order.

| Field family | Meaning |
| --- | --- |
| `hold_t` | Zero for no pending request on title t, otherwise the requested branch plus one |
| `shelf_t` | Shelving lane for title t, 0 for display, 1 for open shelves, 2 for compact stacks |
| `trip_b` | Minutes until arrival at branch b, from 0 to 90, or −1 for a suspended route |
| `crew_b` | Available parallel workers at branch b, from 0 to 6 |
| `ahead_j` | Copies ahead in service line j at arrival, from 0 to 120 |

The 120 fields use decimal indices without leading zeros. The reservation desk uses lane 3. A line number is four times its lane plus the destination branch. Handling takes 1, 2, 4 or 2 minutes per copy in lanes 0 through 3 respectively. The model treats a line as batches of equal-duration jobs handled by the available crew. Estimated completion is the arrival time plus one handling interval for the new copy and one for each full crew-sized batch ahead. A suspended trip or zero crew gives a raw score of −1.

The panel displays 0 for paused service, 1 through 24 for the next five-minute boundary rounded up, and 25 for anything beyond two hours. For example, three books ahead of a compact-stack return with two workers and a four-minute trip give 12 minutes and band 3.

## Traffic

The ordinary session keeps one tray open for 32 refreshes. Reading groups return copies together. Most updates change a few queue counts, requests or shelving assignments. Periodically a bundle leaves and another arrives, or the operator sorts the tray by branch or title. One branch pauses and resumes processing.

The adverse session cycles between three intake desks with mixed returns. Each visit replaces part of a tray. Arrivals, backlogs, staffing and several reservations change together. Equal codes may move to entirely different positions. Changes in list order can require a different reply even when the underlying service estimates agree.

## Reusing the work

The specialist separates two small mappings. The first maps all 192 copy codes to 16 service lines. A hold sends all four home codes for a title to one line. Releasing it restores the four home routes using the current shelf assignment, including changes made during the hold. The second maps each line to its displayed band. A backlog edit affects one line. A trip or staffing edit affects the four lines serving that branch.

All replacements are applied before either mapping is refreshed. Overlapping edits can nominate the same entry twice. When the number of nominations reaches the table size the specialist refreshes the whole table. Repeated evaluations read the same final values.

Both mappings fit in byte translation tables. Composing them yields exactly the band that the individual calculation would produce for every valid code. Translating the current tray preserves order, insertions and duplicate positions. Equal packed replies share an immutable result tuple. Setup, table maintenance and output conversion are local to the call.

A general runtime could use the same split when a small set of routing decisions feeds a shared calculation. It would need exact dependencies for both stages, including branch choices, and a bounded set of input and intermediate codes. Larger domains would need another representation or direct evaluation. A small tray can leave little work to amortize setup, and producing a changed tuple still costs one entry per position.

Run `python3 -B check.py` to compare complete replies against fresh calculations, reversed update order and a hand-checked sequence covering hidden changes, interruptions and reordered copies.
