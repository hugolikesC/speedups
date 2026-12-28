# Reconciling reports from regional weather stations

A gateway checks its arrival log against scheduled observation times. For
each requested station and UTC interval start, return the zero-based index
of the first packet received, or −1 if absent. Keep request order and
duplicates. A later correction or retry never displaces the first packet.

Each immutable row holds nine integers in this order.

| Position | Meaning |
|---|---|
| 0 | Station number, 1 through 999 |
| 1, 2 | Device day since campaign origin and minute of day, 0 through 1,439 |
| 3 | Signed device clock offset from UTC in minutes, positive east |
| 4 | Observation interval in minutes |
| 5 | Timestamp labels the start (0) or end (1) of the interval |
| 6, 7, 8 | Temperature in tenths of a degree Celsius, relative humidity percent and rainfall in tenths of a millimeter |

Days have 1,440 minutes. Each packet supplies its own offset. To recover the
UTC start, subtract that offset from the device timestamp, then subtract
one interval if the device labels the end. The key equals 1,000 times the
UTC start minute plus the station number. For example, station 17 reporting
a ten-minute interval ending at midnight on day 1 with offset +570 has UTC
start minute 860 and key 860017. Distinct readings can share a key. The
lookup assumes valid timestamps and one observation series per station.

Both synthetic exports cover six hours starting at 13:00 UTC. Twenty
stations use UTC or offsets of +570 and +600 minutes, with intervals of
5, 10, 15 or 30 minutes. Two scheduled checks cover all stations at the
start and five hours later. One device misses its first sample during
startup. Ordinary traffic includes short delivery delays and retries.
In the adverse export, five stations remain offline, the others release
a four-hour backlog out of order, and lost acknowledgements cause more
retries. The log preserves arrival order in both cases.

The baseline builds a set of requested keys, scans once and removes each
key on its first match. It stops when the set empties. For N packets and
Q requests this costs O(N + Q) expected work and O(Q) space under ordinary
hashing assumptions. Every call includes setup and answer construction.

Run `python3 -B check.py` from this directory. The independent check converts
requests back to device time and tests both seeds, midnight crossings,
negative UTC minutes, repeated requests and absent reports.
