# Section covers per print sheet

A print shop needs the number of copies of each section cover that fit on one
sheet. Its printable area is 108 by 144 picas. The cutter separates complete
horizontal rows first. Within each row all copies have the same orientation,
but the next row can turn by 90 degrees. Adjacent copies and neighboring rows
need a one-pica gap. The printable area already excludes the outer margins.

A six-byte big-endian record holds a four-digit ASCII size tag followed by a
two-byte section number. The first two digits give the trimmed width and the
last two the height, both from 08 to 99 picas. The preparation step extracts
the tag used by the printer. Distinct sections with a common tag have exactly
the same cutting options.

For example, tag 2433 gives four upright copies per row or three turned
copies. With zero through four upright rows, filling the space left over
with turned rows gives 15, 16, 17, 15 and 16 copies respectively. The best
plan has two upright rows and three turned rows.

## Calculating the capacity

Adding one pica to each trim dimension and to each sheet dimension accounts
for the internal gaps. Each cell now includes a trailing gap, and the extra
pica on the sheet absorbs the final one. When both row types carry the same
number of covers, short rows alone suffice. Otherwise the direct calculation
tries each possible number of tall rows and fills the remaining space with
short rows. Every additional short row that fits increases the count, so
this finds the optimum under the stated cutting rule.

The batch implementation reads the packed digits directly. Subtracting the
ASCII zero in each byte leaves values from 0 to 9. A shift, multiplication by
ten and addition combine both pairs at once. No intermediate byte exceeds
99, so the two decoded dimensions cannot interfere.

There is also a shortcut for choosing rows. Let a and b be the padded short
and long sides. Adding a tall row consumes space for either floor(b / a)
short rows or one more. If neither case improves the total, all short rows
are optimal. If neither reduces the total, as many tall rows as fit are
optimal. Otherwise the batch version checks all the mixtures.

The batch keeps the result under both the original and rotated tags. A later
section can reuse either entry because both allow the same two orientations.
The dictionary starts empty on every call and holds at most 8464 tags. Each
new size can add two entries, even if the other orientation never appears.
Small jobs with unrelated sizes can spend more work on indexing and testing
the bounds than they save.

## Synthetic records and checks

The generator steps through the 92 by 92 size grid with stride 269, coprime
to 8464. Distinct requested residues therefore select distinct tags. The
section number increases modulo 65536 and cannot repeat within a generated
batch. The check independently tries both row counts using physical gaps for
every allowed size and compares the ordered answers in both directions.
