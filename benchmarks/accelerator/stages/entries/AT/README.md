# Workday labels for a print workshop

A production calendar lists print jobs by the day the shift opened. Each
row also carries the ISO week used to file the weekly run sheet. The input
is an integer start time in microseconds since 1 January 2000 at midnight
UTC, from zero through 10^15 inclusive. The workshop opens a new workday
at 06:00 UTC every day. The clock uses fixed 24-hour days.

At 05:59:59.999999 UTC on 1 January 2000, the label is
`Fri 31 Dec 1999 (1999-W52)`. One microsecond later it becomes
`Sat 01 Jan 2000 (1999-W52)`. That Saturday still belongs to the last ISO
week of 1999. Using the calendar year for both parts would misfile it.

## From timestamps to labels

`prepare` subtracts the opening time, divides by one day with downward
rounding and adds the Gregorian ordinal of the epoch. This also handles
the first six hours of the input range. `finish` uses the resulting date
and its ISO calendar fields to print a fixed English label.

`fast` folds the epoch and opening time into a single offset before
division. It stores each completed label by workday in a local dictionary.
Many distinct job starts can therefore share one date conversion and one
string. Even different dates can share year text and the two-digit text
used for day numbers and ISO weeks. The latter uses a 54-slot list because
the largest ISO week is 53. Text is filled only when needed.

The batch is read once in input order. The tables grow with the number
of workdays and calendar years encountered. A temporary list also holds
one reference per job while the final tuple is built. With few jobs or one
job per day, building and filling the lookup structures can cost more
than the formatting they save. All derived values are local to the call.

## Synthetic schedule

The generator steps through a cycle of 10,000 workdays. The stride always
ends in 1 and is therefore coprime to 10,000. The first 8,192 residues
all select different workdays. Within each workday, the
offset advances by ten minutes plus one microsecond per input position,
wrapping at one day. This increment is coprime to the number of
microseconds in a day. Even a batch on one workday has distinct start
times. The conversion accepts any ordering, including repeated timestamps.
