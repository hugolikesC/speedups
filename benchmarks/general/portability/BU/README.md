# Exporting package status pages

Each row is a tracking snapshot for one package. An export produces one
complete page record per row, preserving order and duplicates. The page
contains the package reference, status code, latest scan time, opening and
closing times of the current window, and minutes overdue. All six fields
are integers. Presentation and delivery of the pages are outside the job.

## Input

`cases(seed)` returns an ordinary manifest and an exception manifest. Each
contains 384 rows and an empty request tuple. A row holds twelve integers
in this order.

| Position | Meaning |
|---|---|
| 0 | Positive synthetic package reference |
| 1 | Snapshot minute |
| 2, 3 | Original appointment opening and closing minutes |
| 4, 5, 6 | Label creation, carrier intake and local depot scans |
| 7, 8 | Latest van dispatch and latest missed attempt |
| 9 | Package ready for collection |
| 10, 11 | Receipt by the customer and return to sender |

Times are minutes from a common origin with 1,440 minutes per day. Zero
means no scan. The label is present. Scans follow the package history and
never postdate the snapshot. A second dispatch can follow a miss. If a miss
and dispatch share a minute, the miss takes precedence. Collection follows
a ready scan. Receipt and return are mutually exclusive terminal events.

## Page rules

Status codes 1 through 5 mean labeled, accepted, at depot, out for delivery
and missed delivery. A miss moves the appointment to the same clock times
on the day after the miss. A later dispatch restores status 4 with that
revised window. For example, a missed Monday delivery with a window from
8 to 10 in the morning has a Tuesday retry due by 10 a.m. If it remains
open at a quarter past ten on Tuesday, the page shows 15 minutes overdue.

A ready scan opens a 48-hour collection window with status 6. After the
closing minute the status becomes 10, expired, and the latest scan stays
unchanged. Active pages show the positive part of snapshot time minus
closing time. Delivery to the door, collection and return use codes 7, 8
and 9 respectively. Terminal pages clear both window fields and overdue
minutes.

## Traffic and checks

The ordinary export covers several planned delivery days at one afternoon
snapshot. Each first attempt has a one-in-eight chance of a miss. The
adverse export covers older packages with a missed first attempt, mixing
retries, collection, expiration, returns and unresolved cases. Both exports
omit future scans. They use a simplified calendar without holidays or
time zone changes and model at most one missed attempt per package.

`compute(row)` renders one page by reading the fields it needs.
`special(rows, requests)` unpacks the records in one pass and constructs
the full answer tuple. Its work and output storage grow linearly with
the row count. Run `python3 -B check.py` here with Python 3.10 or later.
The checks compare both paths with chronological scan selection and test
window boundaries, all status codes, repeated rows and exact output types.
