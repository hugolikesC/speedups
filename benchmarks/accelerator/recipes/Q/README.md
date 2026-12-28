# Shortlisting workshop material requests

A community workshop needs a shortlist of jobs that can start during its next
four-hour session. Each request needs stock from a single matching lot and a
contiguous block of time on one tool. A helper can pick any one suggestion.
The shortlist makes no reservations, so two suggestions may use the same bin
or tool slot.

## Board and edits

The input is `((k, aisles, bins, bookings, tickets), frames)`. IDs and slot
numbers start at zero. All positions stay fixed for the stream.

- Each aisle has an integer access flag, 1 for open and 0 for closed.
- Material `m` occupies bins `2*m` and `2*m + 1`. A bin records its fixed
  aisle and a piece count from 0 through `2**63 - 1`. Use the fuller
  accessible bin, choosing the lower bin ID on ties.
- A tool calendar contains eight ASCII bytes, one per half hour. A zero
  means free and a one means booked. Choose the earliest fitting start.
- Each ticket holds a material ID, positive piece count, tool ID, duration
  of one to three slots and priority from 0 to 2. Higher priority comes
  first. Earlier ticket IDs win ties.
- Each frame supplies three groups of absolute replacements for aisle
  access, bin counts and calendars in that order. Each group contains
  unique IDs paired with their new values. All edits take effect together.

Every reply lists up to `k` feasible picks as tuples of ticket ID, aisle,
bin ID, tool ID and start slot. The limit runs from one to the ticket count.
The local stream models a rolling stocktake and a temporary aisle closure.
The turnover stream replaces many counts and calendars between sessions.

## From shared inputs to a larger ranking

The ordinary solution groups tickets by priority once. Each frame it checks
them in order and stops as soon as enough qualify.

The integrated solution uses `graph()` to share aisle access across bins,
compute the usable quantity and preferred bin for each material, and find
each tool's first gap for each duration. Lists built from the tickets connect
these outputs to the larger request table. A quantity change or a switch
between possible and impossible bookings triggers a fresh check of the
affected tickets. Each changed score goes to the index made by
`rank(initial, k)` once, even if both inputs changed. Ineligible tickets
score −1 and drop out of the visible reply.

In the hand example, two bins each hold five pieces. Closing the first
aisle moves the pick to the second bin. A booking change shifts the first
available start from slot 1 to slot 4. Both tickets keep their ranks. The
reply always takes these details from the latest graph outputs.

Local edits can preserve most ranking work. Compiling the graph, indexing every
ticket, comparing graph outputs and maintaining the ranking can outweigh
that benefit, especially when the ordinary scan fills the shortlist early
or many requests change together.

With the package on the import path, run `python3 -B -S check.py`. It checks
a hand-worked board, all 108 combinations of a small board's access flags,
three stock levels per bin and three calendars, and both streams on two
seeds. A separate calculation enumerates feasible jobs and sorts them.
The checks exercise default settings, `verify=True`, `strategy="direct"`
and `strategy="reuse"` with capacity 3 and verification. Explicit graph and
ranking indexes manage their own state in all four cases.
