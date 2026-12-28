# Cabinet cut lists using BL ordered rules

A cabinet shop needs a list of horizontal blanks for each unit in a
production lot. The BL `paint` operation fits this problem because every
matching rule emits one item in catalog order. The ink field carries a
stock code. The input width is the outside cabinet width in millimetres,
and the signed adjustment sets the cut length relative to that width.
Lengths have a minimum of one millimetre. Two identical shelf entries
mean two physical blanks. The output preserves both.

## Cabinet specification

Each record pairs six categorical bytes with a width from 460 to 1,200.
The bytes select side thickness (15, 18 or 22 mm), shelf count (0 to 5),
back (open, overlay or paired braces), front (open, hinged or sliding),
base (none, flush or inset) and presence of a light channel.

The catalog lists top and bottom first, then rear parts, shelves, door
hardware, plinth and light channel. For example, 18 mm sides in a 700 mm
unit leave 664 mm between sides. Each shelf has another 2 mm of clearance,
so a two-shelf unit includes two 662 mm cuts. Switching sliding-door kits
replaces one contiguous block of rules. All three kits include two tracks
and one kit also has a cover strip. These synthetic dimensions define a
parts-list exercise. It excludes vertical components and stock nesting.

## Two order streams

- Ordinary production covers six fit-outs of 24 cabinets each. Each fit-out
  shares a side thickness, back, base and lighting choice. Front, shelf
  count and width vary by cabinet. The hardware kit changes after lot three.
- Custom work covers 24 orders of four sliding-door cabinets each. Each
  order switches to a different kit after the first. Other options vary
  within an order. The short runs leave fewer records per catalog revision.

The original road example derives width from zoom and lane class. Here
width varies independently of configuration, selectors repeat along the
assembly sequence, and hardware revisions can move later catalog entries.
Each batch applies its splice before emitting any cut lists.

## Specialist and checks

`special` handles BL's `paint` payloads. It groups consecutive rules testing
the same sequence of columns. Each group maps its required values to
the matching actions in order. A lookup uses the same columns from the
record, so contradictory requirements cannot match. A configuration cache
holds the resulting actions only until the next edit. Each cabinet still
gets its own lengths. All grouping and materialization occur inside the call.

Alternating selector layouts can produce nearly as many groups as rules.
A revision discards all cached configurations, even when only a few rules
change. Both costs matter for small, varied orders.

Run `python3 -B check.py /path/to/trial.py` with Python 3.10 or later.
The check compares complete ordered outputs and types for seeds 1 and 2,
plus explicit examples with duplicate parts, conflicting tests, empty
lists, width clamping and changes in rule positions.
