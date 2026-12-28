# Sort packed cartons for a shelf walk

A cart travels up odd aisles from bay 00 to 99 and returns down even
aisles from bay 99 to 00. At each bay the picker visits the left side
first as seen in the direction of travel. Shelf markings L and R are
fixed relative to increasing bay numbers. Within a side, cartons go in
ascending shelf level and then carton number.

The tag `08-42L-3:BX0000000000123` gives aisle 08, bay 42, side L,
level 3 and a carton number. Its sort key is `0857R3:BX0000000000123`.
The bay and side in the key describe visit order. The original tag
remains the physical address. Ordinary ascending string order on these
keys puts a batch in walking order.

Valid tags use this fixed ASCII format, aisles 01 through 48, two bay
digits, L or R, levels 1 through 6 and exactly 13 carton digits after
BX. The generator assigns carton number `8192 * seed + i` to position
i starting at zero. The ranges are disjoint across seeds and even the
largest number fits in 13 digits.

## First batch

The direct conversion splits the tag and reverses the bay and side for
even aisles. The batch version checks the last aisle digit. Odd aisles
need only the two hyphens removed. In an even aisle, subtracting each
bay digit from 9 gives exactly 99 minus the bay, including leading
zeros. One translation also swaps L and R. A local dictionary shares
this operation across aisles, levels and cartons. There are at most
200 distinct bay and side pairs.

For fewer than eight tags the batch uses the direct conversion. For
larger batches it samples up to 48 positions. If at least a quarter
are repeats, it converts each distinct tag once, then looks up every
original position in order. This extra dictionary can grow to the
number of distinct tags. All temporary tables are built during the
call and discarded afterward.

Sampling can miss repeats or overstate them in periodic input. The
choice affects work only. Setup, slicing and dictionary operations can
outweigh the saved conversions on short or mostly distinct batches.
