# First receipt of a room booking

A calendar service checks which scheduled starts have reached an import
batch. A wall panel and a building controller can report the same booking
with different clocks. For each requested start, return the zero-based index
of its first report in arrival order, or −1 if it has not arrived. Keep
request order and duplicates. The first row identifies the original receipt
even if a later report gives a different duration.

## Data contract

Each row is an eight-integer tuple in this order.

| Field | Meaning |
|---|---|
| room | Unique room number from 1 through 999 |
| day | Device calendar day relative to a common epoch, −365 through 365 |
| hour | 0–23 in 24-hour mode or 1–12 in AM or PM mode |
| minute | 0–59 |
| clock | 0 for 24-hour time, 1 for AM, 2 for PM |
| offset | Device time minus UTC, in minutes from −840 through 840 |
| duration | Positive scheduled minutes |
| source | 0 for panel, 1 for controller |

Convert 12 AM to hour 0 and 12 PM to hour 12. Subtract the supplied
offset from the device minute count, including the day. The integer
lookup key is 1,000 times the resulting UTC minute plus the room number.
For example, room 101 at midnight on day 0 with offset +330 and the same
room at 18:30 UTC on day −1 both give −329899.

The offset is authoritative for that report. The application does not infer
time zones, resolve conflicting revisions or match overlapping intervals.
Room and start minute define identity. Duration and source are metadata.

## Batches

`cases(seed)` builds an agenda for six rooms at each of three offices.
Panels use a mixture of 12-hour and 24-hour clocks. Each controller also
sends the opening booking of each day in UTC. Requests come from the
planned calendar in chronological order before delivery. One planned
booking in each audit has no receipt yet.

* **ordinary** checks a day at one office against five weekdays of panel
  uploads followed by controller summaries.
* **adverse** checks the opening round at all offices during a reconnect.
  A live controller snapshot arrives ahead of two weeks of queued records.
  Most requested starts occur early, while the missing report requires
  checking the backlog.

## Baseline and checks

`project(row)` returns the integer key. `special(rows, requests)` groups
pending keys by room using the remainder modulo 1,000, including for
negative keys. It scans arrivals once, converts the clock only for rooms
with unresolved requests, and retires each key on its first match. It
builds and discards these tables on every call. For N rows and Q requests
this takes expected O(N + Q) work and O(Q) additional space.

Run `python3 -B check.py` in this directory with Python 3.10 or later.
It checks both seeds against a separate clock conversion and a linear search
per request, including day crossings, noon, repeated requests and misses.
