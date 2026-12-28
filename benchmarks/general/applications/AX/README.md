# Preflight for a printed catalog

A publisher checks a fixed-grid proof before sending a new releases
catalog to the printer. Each page can hold 60 rows of 80 cells. The
report counts rows that would run off the right margin and pages that
would run off the bottom. A row can violate the width limit even when
its page fits vertically.

## Input and report

Each snapshot is a complete byte string. Line feed (10) ends a row,
including an empty row. Form feed (12) ends a page. Any other byte takes
one cell, including spaces and unrecognized bytes. A nonempty row at a
page boundary or end of input counts even without a line feed. A trailing
line feed adds no extra row. Empty pages have height zero.

`scan(data)` returns seven fields in order.

1. Number of form feeds
2. Greatest row width
3. Number of rows wider than 80
4. Greatest page height
5. Number of pages taller than 60
6. First page fragment
7. Last page fragment

Each fragment records its line feed count, first row width and trailing
row width. The trailing width is zero immediately after a line feed.
There is always a fragment on each side of a form feed, even when empty.
For an empty snapshot all counts and widths are zero.

For example, joining 50 cells to another 35 cells with no intervening
break produces one 85-cell row. Neither piece alone exceeds the limit.
The result is `(0, 85, 1, 1, 0, (0, 85, 85), (0, 85, 85))`.

## Combining pieces and updating proofs

`merge(a, b)` joins the two boundary rows and the two boundary page
fragments. It removes their separate contributions to both violation
counts and adds the combined contributions. Joining cannot shrink either
boundary width or page height, so the previous maxima and the joined
dimensions suffice. The outer fragments change only on sides with no
form feed. This reconstructs exactly the report for concatenation and
therefore works with any grouping of consecutive pieces.

`special().apply(data)` accepts one snapshot at a time. Reuse the same
instance across calls. It compares the entire proof with the previous
one, then checks unchanged pages by exact bytes and a verified end boundary
at each page position. Changed pages are measured afresh. Reordering
sections can defeat page reuse. Processing and storage are linear in
snapshot size in the worst case. Merging two reports costs constant work.

## Synthetic workload

`cases(seed)` starts with an empty spool, followed by twelve complete
proofs per day for two days. Ten subject sections contain invented book
listings, with occasional long notes. During the first and last three
checks each day, editors make five to thirteen insertions, withdrawals
or revisions per check. A single correction falls in the six quieter
checks. Repeated proofs remain in the stream. No edit positions are sent.

Run `python3 -B check.py` from this directory with Python 3.10 or later.
The checks include a bytewise reference, arbitrary binary data, multiple
split positions, both merge groupings and interleaved instances.
