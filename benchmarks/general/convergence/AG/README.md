# Parcel presence at eight sorting chutes

A warehouse display tracks whether a parcel is waiting at each of eight
pickup points. When the display reconnects, it has a saved status byte and
a chronological log of sensor reports for each bank of chutes. Recover
one final status byte per bank, in input order.

## Sensor rules

Bit i means chute i last reported a parcel present. For i from 0 through 7,
event i clears that bit and event i + 8 sets it. Reports are absolute, so
retransmission is harmless. A silent chute keeps its saved bit. Each event
has 128 possible successor states. Once every chute has reported, the final
byte is independent of the starting byte.

For example, start at 5 with chutes 0 and 2 occupied. Reports 8, 9, 9, 0
confirm chute 0, report chute 1 occupied twice and then clear chute 0.
The final byte is 6, with chutes 1 and 2 occupied.

## Input model

Each seed produces 12 independent bank histories. One bank in each group
of four has a spare chute with no traffic. Each active chute gets a traffic
weight from 1 to 8. Each log contains 4,096 to 6,144 changes in parcel
presence. A weighted draw selects the next chute to receive a parcel or
have one collected. The sensor emits its new state and repeats the report
with probability 1 in 32. The saved byte can have any value.

This models last reported occupancy. It cannot identify parcels or
determine whether a silent sensor still reflects physical conditions.

## Manual method

For each chute, search backward for the last report that would change
its initial bit. If there is none, keep the bit. Otherwise search for an
opposite report after that position. Apply the change only if there is
no such report. The two reports for a chute affect only its own bit, so
processing the chutes independently preserves the final state. This also
handles arbitrary repeated reports and empty logs.

The method uses at most two byte searches per chute, with no log slices
or retained index. A missing report can require a full search. Worst-case
work is linear in the total event count plus the number of histories for
this fixed bank size. Working space is constant apart from the answers.

Run `python3 -B check.py` in this directory on Python 3.10 or later. The
checks compare complete answers to chronological replay on both seeds,
every single transition, empty inputs and additional edge cases.
