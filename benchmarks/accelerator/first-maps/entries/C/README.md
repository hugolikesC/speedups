# Format bus departures for a platform display

A terminal takes compact timetable labels as printable ASCII bytes. An underscore marks a word break. The display uses uppercase letters and spaces, preserving the time, route number and punctuation. For example, `06:00_r001_to_cedar_park_via_cedar_lane_bay_a` becomes `06:00 R001 TO CEDAR PARK VIA CEDAR LANE BAY A`. Each input produces one bytes line in the same position.

## Synthetic timetable

`unique(seed, n)` returns the first n rows of a schedule of 128 routes, each with 64 departures spaced 15 minutes apart. The route numbers are consecutive modulo 999, so they are distinct within a schedule. Each route has one departure per quarter hour, making the pair of route and time unique across all 8,192 rows. Services using the same bay in one quarter hour have different minute offsets.

The seed rotates route numbers, departure minutes, destinations, intermediate stops and bay letters. All names are synthetic. The schedule uses integer arithmetic and fixed ASCII formatting. The batch formatter also accepts mixed schedules, reordered rows and duplicates.

## Formatting one batch

`convert` replaces underscores and uppercases the result. Both rules act on individual bytes. The space produced by replacement is unaffected by uppercasing. A single translation table can therefore implement both operations exactly.

`fast` uses the simple conversion for fewer than eight lines. Otherwise it builds the table inside the call and maps `bytes.translate` over the lines. At 256 lines or more it first samples up to 32 evenly spaced positions. If at least a quarter of those positions repeat a sampled value, a local dictionary groups all lines by exact byte equality. Each distinct line is translated once and the original sequence determines output order. A single distinct line allows tuple repetition. All temporary data belongs to this call.

The sample only selects an algorithm. A regular pattern can make the sample misleading in either direction. Hashing many distinct lines and storing a dictionary can cost more than translating every line. Building the translation table also costs work on small batches. This rule assumes literal ASCII word breaks and single-byte case conversion.

Run `python3 -B -bb check.py` with Python 3.10 or later. The checks cover two full schedules, hand-worked display lines, all printable ASCII characters, batch boundaries, mixed inputs and repeated or misleading samples.
