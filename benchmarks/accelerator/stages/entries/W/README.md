# Section outlines for an interactive map

A map editor associates each marker with the hexagonal section to highlight
when that marker is selected. The export returns one SVG polygon `points`
string per marker in input order. Several markers can highlight the same
section. The editor keeps their separate identifiers to bind each highlight
to the correct marker.

In `01/00|P0000000000002`, the first five characters give column 01 and row
00. Both coordinates range from 00 to 99. The suffix identifies the marker.
The synthetic generator allocates 8,192 consecutive marker numbers per seed.
It steps through section numbers modulo 10,000 in increments of 137. Since
137 and 10,000 are coprime, the first k addresses are distinct for every
permitted k. The address sequence then repeats from the start.

## Geometry

Each section occupies a box 28 units wide and 24 high. Columns start 21
units apart. Odd columns sit 12 units lower, so neighboring sections share
sloping edges. Rows within a column start 24 units apart. The example above
has its box at (21, 12). Starting at the left vertex and proceeding clockwise
in SVG coordinates gives the following six points.

```text
21,24 28,12 42,12 49,24 42,36 28,36
```

## Reuse within one export

The direct version extracts the section, computes its vertex coordinates
and formats the points. The batch version remembers the finished string
for each section it encounters. Another marker in that section needs only
the five-character lookup.

Even distinct sections can share formatting work. All sections in one
column use the same four horizontal coordinates. The three vertical
coordinates depend on the row and the parity of the column. The batch
version formats these pieces on demand and joins them in vertex order.
Separate row tables for odd and even columns preserve the half-row offset.

All tables start empty on each call. At most 100 column entries, 200 row
entries and 10,000 section strings can be retained alongside the output.
For short batches with few shared axes, slicing, hashing and allocating the
tables can cost more than computing each polygon directly.
