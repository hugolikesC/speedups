# Dual-unit size labels for storage bins

A shelf label gives the internal width, depth and height of a rectangular
bin in millimetres and fractional inches, plus nominal capacity in litres.
The serial identifies a physical bin in the stock export. It belongs on
the inventory tag and can be left off the size label.

Each printable ASCII byte record contains fourteen serial digits, one
space and three dimensions separated by lowercase x. Dimensions are
decimal integers from 1 to 9999 mm without leading zeros. For example,
`00000000000001 300x200x100` gives the size `300x200x100` and this label.

```text
300x200x100 mm / 11 13/16 x 7 7/8 x 3 15/16 in / 6.0 L
```

## Conversion

`prepare` slices off the serial and space. `finish` converts each side
to the nearest sixteenth of an inch. One millimetre is exactly 80/127
of a sixteenth. The denominator is odd, so integer millimetres never
produce a halfway tie. Adding 63 to the numerator before dividing by
127 and taking the integer part rounds correctly. The remaining
sixteenths are reduced to a fraction.

Capacity comes from the original millimetres. A tenth of a litre is
100,000 cubic millimetres. Halfway cases round up. This assumes straight
sides and ignores any ribs or taper.

## Sharing work within one batch

Many bins have identical dimensions. Even distinct sizes can share
individual sides. `fast` keeps a local dictionary of complete labels
and another of parsed millimetres and formatted inches for each side
token. A depth can reuse the conversion of an earlier width. Every
record contributes a result at its original position. Neither lookup
survives the call. If almost every side is new, dictionary insertion and
storage can outweigh any savings.

`make` assigns a different serial to each record. The model at a
position is its remainder modulo the requested number of sizes. Width
cycles through 100 choices with step 37 and depth through 99 choices
with step 41. Each step is coprime to its cycle length. Two model
numbers with the same width and depth must therefore differ by a
multiple of 9,900. This keeps all requested models distinct through
8,192.

Run `python3 -B -bb check.py` to check the hand examples, independent
rational conversions, size counts, permutations and mixed batches.
