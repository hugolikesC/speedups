# Equipment rounds

A maintenance tablet shows the nine nearest stations on a circular
exhibition route. As the inspector walks, the same devices change places
on screen. In both test streams, about 99% of fields shared by consecutive
panels keep their value and type, yet every panel changes their relative
order.

`records.cases(seed)["equipment-rounds"]` returns 144 independent Python
dictionaries. Each snapshot covers 27 devices. Six fictional galleries
each have six stations, with a beacon, a button and a speaker at each.
The inspector makes two circuits, refreshing at every station and halfway
to the next one. Distance ties favour the station ahead. The selection
changes on 72 of 143 transitions.

Each key combines the gallery, display, device and field, as in
`Amber / Écho / beacon / online`. A device reports a Boolean connection
flag and its battery percentage, which is null while disconnected. An
extra task field appears for a lost link or a charge at or below 15%.
Battery and link changes can occur off screen. On leaving a station the
inspector resolves at most one outstanding task.

## Reproduce

Run `python3 -B -bb check.py` with Python 3.10 or later. The check derives
the nearest stations by fixed offsets, verifies the status and service
rules and compares complete compact UTF-8 objects across fresh builds.
The JSON preserves insertion order, including quoted and non-ASCII labels,
with no trailing newline.

| Seed | Fields | UTF-8 bytes | Stable / shared fields | Key set changes | Pure reorders |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 8,152 | 350,167 | 7,553 / 7,627 | 74 | 50 |
| 2 | 8,160 | 350,415 | 7,551 / 7,630 | 72 | 51 |

Shared fields match by key across adjacent snapshots. A pure reorder
preserves every key and typed value. Key sets can also change when a
task appears or clears, even if the same devices remain visible.

The route, readings and maintenance events are synthetic. The fixed
walking pattern makes the changes more regular than an unscheduled
inspection. The check reports field changes and JSON size without timing
an encoder.
