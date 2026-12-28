# Font inventories for fixed-cell displays

This application uses the `cover` operation from trial BP. A venue prepares
a batch of signs for several models of display. Before sending the bitmaps,
the installer needs the sorted list of glyph slots each model will use.
Repeated cells need only one copy of a glyph. Each answer is a byte string
of slot numbers, in ascending order, with one answer per model in input
order.

## Workloads

Both jobs use the same twelve generated device profiles. A cell is one byte.
The first translation converts padding to a space and a rule marker to a
hyphen. The next folds ASCII letters to uppercase. Every model retains
printable ASCII and packs six to twelve of sixteen optional pictogram banks
in catalog order starting at slot 128. Each bank contains eight symbols.
A missing glyph displays a question mark.

* The ordinary job contains eight to twelve hall panels with 24 listings
  each. A listing occupies 40 cells and includes a time, room, activity,
  direction arrow and sometimes an extra symbol. Most symbols come from
  text and three pictogram banks.
* The adverse job is a single 16-line proof sheet. Each line samples four
  to seven symbols from one bank and labels their positions. All banks
  appear in a short buffer, so small differences between profiles can
  affect the output and leave little shared work.

The sign data combines repeated text, padding and scattered high byte
values. The model tables have a common core, compacted optional banks and
a fallback character. This differs from assigning a contiguous range of
local zone codes to depots.

## Specialist

For a byte string, delete its bytes from the ordered sequence of all 256
byte values. The remainder contains exactly the absent values. Delete
those from a fresh traversal of the same sequence to obtain the sorted
distinct values present. The specialist builds the sequence once per
call and uses the built-in deletion operation for both passes.

It reduces the input before applying the shared path. Each translation
maps one cell independently, so dropping duplicates cannot change the set
of destination slots. For each profile it repeats the two deletions on
the mapped symbols to handle collisions and restore numeric order. The
two extra traversals of 256 values per profile are fixed overhead even
for a tiny alphabet. The specialist processes profiles independently,
including profiles with identical inventories.

This model excludes shaping, variable-width text and multi-byte glyphs.
Position-sensitive rendering and searching still need the full sequence.
The standalone checks also cover those operations through direct fallback.

Run `python3 -B check.py /path/to/trial.py` from this directory. The checks
compare the three trial functions and the specialist with independent byte
indexing, including empty inputs, repeated profiles and colliding maps.
