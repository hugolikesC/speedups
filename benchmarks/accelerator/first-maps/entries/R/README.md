# Weekly bookable sessions for park courts

A park manager needs the number of complete bookings each facility can offer in a normal week. A row describes a group of identical courts that close together for maintenance. For example, the following input and output are printable ASCII bytes.

```text
P0000000001|4|60|08:00-18:00|09:00-16:00|We|12:30-13:30
P0000000001|248
```

Each court normally offers ten weekday sessions per day and seven per weekend day. Wednesday has two stretches of four and a half hours, each good for four sessions. That leaves 62 sessions per court and 248 for the facility.

## Record format

The seven fields are the facility code, number of courts, booking length in minutes, daily weekday hours, daily weekend hours, maintenance day and maintenance hours. A code is P followed by ten digits. A group has one to twelve courts and a booking lasts 30, 45, 60 or 90 minutes. Day codes run from Mo through Su. A dash means closed in an opening field. Two final dashes mean no maintenance.

Intervals use the fixed form `HH:MM-HH:MM` within one day, with an inclusive start and an exclusive end. The last endpoint may be midnight at `24:00`. A booking can start at opening or as soon as maintenance ends. Unused minutes cannot be combined across the break. The result retains the code and counts available sessions across all courts. The functions assume valid schedules and ignore holidays and existing reservations.

## First batch

`unique(seed, n)` generates synthetic records using integer arithmetic and a small catalog of opening hours. The code increases by 101 per row and fits ten digits throughout the supported range. The order is deterministic. Facilities with different codes can follow the same timetable.

`convert(item)` counts a normal week, then replaces one day's count with the two stretches that survive maintenance. `fast(items)` shares parsed clock intervals and normal weekly plans within the call. Only booking length and the two opening fields determine a plan. The generated catalog permits at most 120 plans even when every input differs. For each row the function adjusts only a day with an actual overlap, scales by court count and emits the original code. Every uninterrupted stretch of length L holds exactly floor(L / booking length) sessions, since booking from its start attains that upper bound.

Batches of fewer than three use direct conversion. An all-equal batch needs one answer. Otherwise, if at least a quarter of the first 16 rows or shorter prefix are repeats, a dictionary groups complete records and restores results in input order. The sample affects only the choice of algorithm. Repeats concentrated late can be missed and an unusually repetitive prefix can trigger unnecessary grouping.

Expected work is linear in row count for bounded fields and ordinary dictionary operations. Beyond output storage, the tables keep one entry per distinct interval and plan, plus one per distinct row when grouping. Small batches and highly varied timetables may pay for tables that see little reuse. Each call starts empty.

Run `python3 -B -bb check.py` with Python 3.10 or newer. The check includes hand calculations, a separate day-by-day booking simulation, mixed batches, duplicates and permutations.
