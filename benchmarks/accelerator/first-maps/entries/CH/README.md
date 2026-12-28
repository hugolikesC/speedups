# Elapsed travel time across local dates

An itinerary export gives the departure clock, departure UTC offset, signed
change in local calendar date, arrival clock and arrival UTC offset. Each
record is one printable ASCII string. For example,

```text
22:00 +14:00 -1 23:30 -11:00
```

The traveler departs at 08:00 UTC and arrives at 10:30 UTC on the same UTC
day. The local arrival date is one day earlier. The result is 150 minutes.

Clocks use 24-hour HH:MM notation. Each offset includes its sign and minutes.
The day field consists of a sign and one digit. Offsets describe the two
actual endpoints, so no date or regional time zone lookup is needed. Each
clock becomes minutes from midnight. Subtracting its signed offset places it
on the UTC scale. The arrival also moves by 1440 minutes per local date change.
The difference is elapsed time, including connections.

## Distinct synthetic records

Each seed selects a traversal of 16 departure offsets, 16 arrival offsets and
64 departure slots. An odd stride modulo 16384 visits every combination once
before repeating. The two printed offsets and departure clock identify that
combination, so even the first 8192 records are distinct. Synthetic durations
range from 45 to 1005 minutes. The arrival date change lies between -1 and +2.
These are examples for processing exports, with no real timetable behind them.

## Batch strategy

Different journeys can contain the same clock, offset or date change. The
batch version parses each distinct token once. A two-character token denotes
days. For clocks and offsets the last five characters give the magnitude,
and a leading minus negates it. This keeps half-hour and quarter-hour offsets
exact, even for a negative offset of less than one hour.

A second cache handles duplicate journeys before splitting them. Mapping
over the original sequence preserves every position. Both caches start empty
inside the call. Batches shorter than five use the individual conversion
directly to avoid creating two wrappers.

Storage grows with distinct records and distinct tokens. When both vary
widely, hashing and keeping two tables can outweigh the parsing saved. The
checks compare both implementations with subtraction of fixed-date timestamps
carrying their own offsets.
