# Weekly headings for a work calendar

A scheduling board shows each job under the heading for its Monday to Sunday
week. The clock time still matters for placing the job within the day.
Each record is a local start time in the form `YYYY-MM-DDTHH:MM:SS`. All
records use the same local calendar, with valid Gregorian dates whose full
weeks fit in Python's date range. No time zone conversion is needed.

For example, `2024-12-30T09:00:00` gives the intermediate date `2024-12-30`
and the heading `2025-W01 (2024-12-30 to 2025-01-05)`. The week belongs
to the ISO year of its Thursday, which can differ from the job's calendar
year. The first stage takes the fixed-width date prefix. The second parses
it, subtracts the weekday offset to find Monday and formats the ISO week
and both endpoints.

## Sharing work

Several jobs on the same day need one date calculation. Different days
can also share a heading. The batch implementation keeps two dictionaries
inside the call. A date string finds a completed heading immediately on a
repeat. For a new date, the integer day number of its Monday identifies the
whole week across year boundaries. Only a new Monday needs formatting.
The loop appends one heading per timestamp in the original order.

Storage beyond the reply grows with the distinct days and weeks. When each
job belongs to a different week, neither dictionary saves work. Building
them also costs extra on small batches.

## Synthetic schedules

The generator cycles through k consecutive dates starting on a day selected
by the seed. Position i always uses day i modulo k from that start. The
clock advances by eleven seconds modulo 86400. These numbers are coprime,
so no clock slot repeats within the supported 8192 jobs, even on one date.
The zero-length schedule returns an empty tuple.
