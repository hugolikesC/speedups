# Find the first printed placement of an artwork

A print shop assembles independently numbered department panels into one catalogue. A proof ticket asks an editor to inspect the first printed occurrence of an artwork. Repeated placements of the same artwork can appear on different pages. A withdrawn submission may still have an outstanding ticket.

## Data contract

The layout is a tuple of placements in print order. Each placement is a tuple of eight signed 31-bit integers. The fields are page number, host department, issuing department, artwork serial, left edge, top edge, width and height. Geometry is in millimetres from the upper left. The issuer owns the artwork number. The host describes where it was printed. Issuer zero identifies shared artwork. Local serials range from 1 to 999.

A ticket appends a three-digit serial to the issuing department number. For example, serial 7 from department 12 has ticket 12007. `project(row)` returns 1000 times the issuer plus the serial. Page and geometry do not change that identifier.

The answer to each ticket is the zero-based position of the first matching row, or −1 if absent. Answers form a tuple in request order, including duplicates. The caller can use a valid position to retrieve the page and box. A result of zero is a valid match.

## Two proof queues

`cases(seed)` uses a local random stream. Each of 64 departments supplies one to three pages measuring 210 by 297 millimetres. Every page contains the publisher's masthead, six department panels in a two-column grid and a shared legend. Panel numbers start over in each department. One submission per department is withdrawn, and the rest are laid out in shuffled order.

Both queues use the same edition of 512 to 1,536 placements. Requests are integer ticket numbers from the submission lists.

* The ordinary queue has 68 tickets. It collects one correction ticket per department, reviews the shared artwork and checks a cancellation.
* The adverse queue has 18 to 42 tickets. It covers the original submissions and shared artwork of the opening two departments. All present items occur within the first six pages. The two withdrawn panels still require an absence check. A full index would include many unrelated departments.

## Baseline and checks

`special(rows, requests)` builds a set of pending tickets, scans the print order once and records only the first hit for each requested number. It stops when the set empties. Each call builds and discards its own set and dictionary. With ordinary integer hashing, expected work is linear in the number of requests plus the rows visited. Storage beyond the result scales with the distinct requests.

Run `python3 -B check.py` with Python 3.10 or later. The reference decodes each ticket and compares the two raw fields separately. Checks include both generated queues, exact types, page geometry, missing references and 1,024 small placement orders. The workload covers first occurrences in a fixed layout. It does not resolve revisions or enumerate later placements.
