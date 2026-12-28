# Studio cue export to RGBW fixture channels

A lighting desk exports one row per cue and fixture. In `C0003 F12 80402080`,
the final eight hexadecimal digits encode red, green, blue and the master
level as four bytes. The controller already knows the destination from the
row order. It needs the four output bytes for each fixture in that order.

The converter scales each color by the master level divided by 255 and
rounds to the nearest integer. It moves the smallest scaled channel to
white and removes that amount from each color. The example scales to
64, 32 and 16, giving the RGBW packet 48, 16, 0, 16. This assumes a
linear desk model where one unit of white replaces one unit of each
primary. Fixture calibration and color management are outside this step.

The generator visits up to 128 cues with 64 fixtures each. The cue number
and fixture number uniquely identify each row. The seed sets the starting
cue and shifts the color and fade program. Four banks of eight lamps share
wash settings, two banks fade in pairs, and two banks have individual
accent levels. This yields both shared settings and distinct rows.

## Batch conversion

Only the eight hex digits affect the packet. A local dictionary lets
different fixtures and cues with the same settings share an immutable
packet. The dictionary is created from scratch for each batch. A uniform
batch needs just one conversion. For batches of at least 32 rows, at most
20 distinct rows in the first 32 triggers an extra grouping by full row.
This avoids repeated slicing on frequent replays. The dictionary preserves
insertion order, and a lookup for each original row restores all duplicates
and positions. Neither shortcut depends on the input order for correctness.

For n rows and d distinct settings, the general path does n expected
constant-cost lookups or projections and d conversions. Memory beyond
the returned tuple includes the packet list, the settings dictionary and,
when grouping, one entry per distinct row. A repetitive prefix can trigger
unnecessary grouping. Tiny batches and rows with entirely distinct settings
can favor direct conversion because slicing and dictionary setup still cost
work. A desk using per-fixture calibration would need to include the relevant
profile in the reuse key.
