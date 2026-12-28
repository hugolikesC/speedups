# Customer support queue dashboard

A dashboard rotates through five departments, polling each queue six
times. Each poll supplies the complete current export. A record contains
a status byte, synthetic ticket number, department, contact channel and
issue category, separated by tabs. A changing share of tickets closes
between polls. Surviving tickets keep their order, some change status
and new tickets join the queue. Each department switch replaces the
entire view. A final shift handoff leaves the dashboard empty.

## Snapshot contract

Each result is a tuple of seven values in this order.

1. Total rows
2. New tickets marked N
3. Assigned tickets marked A
4. Tickets waiting for a reply marked W
5. Escalations marked E
6. First byte as an integer, or None for empty input
7. A boolean indicating a nonempty final row without a line feed

Only a line feed ends a row. Blank rows count toward the total. A trailing
line feed adds no extra row. Only the first byte of each row sets its
status, so unknown tags count toward the total alone. These rules also
apply to binary input, incomplete rows and fragments of a larger export.

For example, the first piece `N\tpart` followed by `E\nW\tbox` forms
two rows, one new and one waiting. The E continues the issue text.

## Two ways to compute the result

`scan` counts line feeds and the four line-feed-plus-tag pairs, with an
extra check for the first byte. `merge` treats the empty summary as an
identity. When the left fragment ends inside a row, the right fragment's
first row continues it. Subtract that row and its apparent status. No
other row start changes. The combined first byte comes from the left and
the final flag from the right. This gives the summary of concatenation
for any split, so merging summaries is associative.

`special()` creates an independent dashboard. Its `apply(data)` method
splits the export at line feeds, extracts the first byte of every nonempty
row into one byte string and counts the status codes there. It reuses the
last reply only on exact equality with the preceding snapshot.

Both scans take linear work. The manual method allocates the split rows
and a status column, and keeps one previous snapshot per dashboard.
The summary alone has constant size. Frequent replacements leave little
scope to reuse a complete reply.

Run `python3 -B check.py` with Python 3.10 or later. Checks include seeds
1 and 2, arbitrary binary inputs, both groupings of three fragments,
unaligned splits, empty and maximum-size inputs, interleaved dashboards
and retained answers.
