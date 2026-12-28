# Opening rooms from a booking calendar

A facilities coordinator needs the first booking of the day for each room
on an opening checklist. The booking gives the start time, group size and
seating layout. Some rooms stay available for walk-ins and have no entry.
The calendar export covers all buildings, including those outside the
coordinator's route.

## Data and lookup

Each row holds six integers in this order.

| Field | Meaning |
|---|---|
| Start | Local minutes from Monday at midnight |
| Building | 1 through 3 |
| Room | 101 through 104 or 201 through 204 within the building |
| Duration | Reserved minutes |
| People | Expected attendance within room capacity |
| Layout | 0 for boardroom, 1 for classroom, 2 for theatre |

A day has exactly 1,440 minutes. Rows are sorted by start time with
building and room breaking ties. Room numbers repeat across buildings.
A room has no overlapping bookings and no booking crosses midnight.

`project(row)` returns the day number times 10,000 plus the building
number times 1,000 plus the room number. Monday is day zero. For example,
Tuesday in building 2, room 103 has key 12103. Requests come from the
floor plan. For each key, return the first matching zero-based row index
or −1 if absent. Preserve checklist order and repeated requests.

## Generated calendars

`cases(seed)` builds two immutable snapshots. The ordinary snapshot
covers five weekdays. Each building keeps one of its eight rooms in
reserve each day. Other rooms have three or four sessions drawn from
four daily slots. The coordinator checks every room in one building per
day, then revisits one checklist entry.

The adverse snapshot extends that same calendar and checklist through
a weekend fair. Each booked room now has eight to twelve short sessions
per day, and the route expands to all three buildings. Each weekend day
adds 25 requests after nine per weekday. Both snapshots include rooms
without bookings. The data is synthetic and assumes fixed local days,
a single export per snapshot and a fixed floor plan.

## Baseline and checks

`special(rows, requests)` builds a dictionary within each call. It keeps
the first index for each key using `setdefault`, then looks up requests
in order. Expected work is linear in rows plus requests. The dictionary
holds one entry per booked room and day. It retains no state across calls.

Run `python3 -B check.py`. The reference decodes each request and scans
the raw building, room and start times. The checks cover both snapshots,
same-numbered rooms in different buildings, midnight boundaries, repeated
lookups, absent rooms, empty inputs and first-occurrence order.
