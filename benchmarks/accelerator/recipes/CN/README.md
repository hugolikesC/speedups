# Routing library tickets as queue counts change

A library assigns three relief desks to the busiest service queues. Each refresh contains a complete workload report for jobs already in progress and an ordered board of distinct tickets awaiting dispatch. Staff need a printable instruction for every pending ticket, including any whose destination changed since the last refresh.

## Dispatch rules

The report is a byte string with one queue code per open job, separated by ASCII whitespace. Codes are case sensitive, such as `hold_South`. The fixed vocabulary lists North, South, East, West, Gallery and Annex in that order. Within each wing the services are `label`, `hold` and `room`, in that order. The three most frequent codes get Relief A, B and C respectively. Earlier vocabulary entries win ties, even at zero, so an empty report assigns all three desks to North.

Each ticket gives a unique integer reference, a queue name from this vocabulary as a string and a positive quantity. Routine work goes to the assigned relief desk or the home wing desk. Jobs exceeding a desk's capacity always go to a specialist.

| Service | Desk limit | Specialist |
| --- | ---: | --- |
| Shelf labels | 24 labels | Print room |
| Hold requests | 4 volumes | Collections office |
| Room bookings | 12 attendees | Events office |

For example, when South holds rank second, a four-volume ticket goes to Relief B. A five-volume ticket still goes to the collections office. Each frame returns the ordered pairs of ticket reference and printed instruction.

## How the stages interact

The Python reference splits the report, counts codes and stably sorts the vocabulary by decreasing count. The integrated version passes each full revision to `words`, which can reuse counts across local edits. Its three winning IDs determine the field replacements passed to `watch`. A queue leaving the top three loses its relief assignment in that same update, even on an empty board.

Each routine ticket reads only its queue's assignment. Specialist tickets read no varying fields. The final `then` stage formats a destination and action shared by potentially many different tickets. References are attached afterward in board order.

Local revisions replace a small batch of report lines and occasionally replace a few pending tickets. Turnover brings new reports and new tickets. Comparing revisions, maintaining read dependencies and building result tuples can dominate these inexpensive rules. The fixed vocabulary is small enough to sort from scratch, and full rewrites leave little document work to reuse.
