# Sorting theatre programmes by season and performance date

An archive lists scanned pages in performance order. Its legacy index
stores a performance date as a decimal DDMMYYYY number. Each export row
starts with that number padded to eight digits, followed by a unique scan
identifier. Several pages can belong to the same performance.

The display key for `29022000 scan-0000000042` is
`1999/00 2000-02-29 Tue`. A season begins on 1 September, so February
2000 belongs to the season that opened in 1999. The four-digit opening
year and ISO date put the labels in chronological order under ordinary
text sorting. The weekday helps readers pick a performance. Pages with
the same date receive equal keys and keep their input order in a stable
sort. The application returns one key per row and leaves sorting to the
archive.

## Two ways to build the keys

The direct path reads the integer field, recovers the date with decimal
division and formats the season, calendar date and English weekday.
This assumes valid Gregorian dates and a fixed September boundary.

The batch path uses two dictionaries created on each call. The eight
digits uniquely represent the integer, including its leading zero when
needed. Matching digits let the batch reuse a complete label without
parsing the date. Even when every date differs, dates in the same month
and year share the label prefix and the weekday of the first day. The
batch adds the number of days since the first and takes the remainder
modulo seven to find the weekday.

The dictionaries grow with the number of distinct dates and months.
A short request or one date per month can leave too little sharing to
cover the extra string slices, lookups and storage.

## Synthetic records

The date pool spans 14,610 days from 1980 through 2019. Starting at a
seed-dependent offset, the generator advances seven days per position
in the pool and wraps at its end. Seven and 14,610 are coprime, so the
first 8,192 positions are distinct. Cycling through the first k positions
gives exactly k dates regardless of the number of scans. Consecutive
ten-digit scan identifiers wrap modulo ten billion and remain distinct
within a batch.
