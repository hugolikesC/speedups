# Factory dispatch backlog

A dashboard polls the complete print report for 18 work centers. Each
center has its own page, separated from the next by a form feed. The
dashboard counts open work orders and sums units still to make for
normal, rush and held orders. It gets no edit locations.

Each seed creates one session across three shifts with 18, 11 and 6 active
centers. At handover the plant archives finished jobs and releases work
to staffed centers. Local corrections, quiet polls and batches of progress
reports from terminals follow. A poll can repeat an unchanged report.

## Exact byte format

A record is the 22 ASCII bytes illustrated below, including the final line
feed. The spaces are literal.

```text
WO#123456 R 0120 0040
```

After the marker come six ID digits, one status letter (N, R or H), four
ordered quantity digits and four completed quantity digits. This example
adds one open order and 80 rush units. Count each complete occurrence
anywhere in the byte string, including repeated IDs. Ignore malformed
or incomplete records and orders with no positive balance. Page headers
are ordinary bytes outside the records.

## Combining scans

The result is `((open_count, normal_units, rush_units, held_units), prefix, suffix)`.
The prefix and suffix retain up to 21 bytes each. Empty input has four
zeros and two empty byte strings. To join two results, scan the left suffix
followed by the right prefix. Sum the left, right and boundary totals once.
Each fragment alone is too short for a record, and every record crossing
the join lies entirely in this combined fragment. A valid record cannot
contain another start marker. Truncating the outer fragments to 21 bytes
restores the exact result of scanning the concatenation, so grouping the
joins differently preserves the answer.

## Online control

The specialist reuses the last answer for identical bytes. Otherwise it
splits on form feeds and looks up the exact contents of each page in the
previous and current reports. A form feed cannot occur within a record,
so page totals add directly. Each occurrence contributes even when several
pages are identical. The outer fragments still come from the full report.

Splitting, hashing and comparing pages still touch the input. Widespread
edits or a file without page breaks can require a full rescan. Storage
covers the latest report and its pages, with temporary space for the
incoming report and parsing. No history accumulates across polls.

Run `python3 -B check.py` here with Python 3.10 or later. The checks use
a separate regular expression parser and cover both seeds, arbitrary
binary bytes, unaligned splits, three-part joins and retained replies.
