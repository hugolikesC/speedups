# First waiting ticket by support desk and service tier

A shift supervisor opens several queue panels on one immutable snapshot.
Each panel asks for the first ticket in each of ten lanes at a desk.
A ticket that qualifies for multiple desks appears once per eligible desk.
Looking up a ticket leaves all its memberships intact.

## Input and answers

A row holds four integers in the order ticket number, desk, service tier
and minutes waiting for a first response. Desks range from 0 through 11.
Tiers 0 through 4 have synthetic response targets of 5, 20, 60, 240 and
1,440 minutes respectively. A ticket becomes due at the target minute.
All memberships of a ticket have the same tier and nonnegative wait.

The projected key is ten times the desk number plus twice the tier, with
one added for a due ticket. Thus a ticket at desk 3 in tier 1 moves from
lane 32 to lane 33 when its wait reaches 20 minutes. Each request supplies
a lane key. Return the first zero-based row index in the supplied order,
or −1 for an empty or unknown lane. Preserve repetitions and request order.
The generated snapshots put the longest waits first and preserve source
order on ties. The lookup itself accepts any row order.

## Traffic

Both snapshots cover arrivals during a twelve-hour shift. Primary desks
have three different mixes of urgent, intermediate and long-target service
plans. The generator draws the tier once per ticket. The longest target
exceeds the shift, so its due lane is empty on every panel.

- Ordinary handover has 480 tickets. Of these, 336 qualify for one desk,
  120 for two and 24 for three. Two supervisors each view three panels and
  share one desk. This gives 648 membership rows and 60 requests.
- During an incident, 720 older tickets each qualify for two of three
  busy desks. Two relief desks handle 48 recent arrivals, including 16
  eligible for both. The 20 requests cover only the relief desks. Matches
  occur near the end of the 1,504 rows, and some lanes remain empty.

## Baseline and limits

The baseline marks requested desks and scans the snapshot backward.
Each matching membership overwrites the saved index for its lane, leaving
the earliest row after the scan. Both tables are built within each call.
For N memberships and Q requests the work is O(N + Q), with 12 desk flags,
120 index entries and Q answers. This approach assumes a small fixed set
of desks and tiers. It still scans every membership for a single lookup.
The model excludes assignment, removal, aging during lookup and routing
conflicts between panels.

Run `python3 -B check.py` in this directory with Python 3.10 or later.
The checks compare against forward searches of the raw fields for seeds
1 and 2, verify types and bounds, and exercise every lane and deadline.
