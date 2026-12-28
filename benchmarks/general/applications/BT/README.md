# Paper catalogue proof pagination

A print shop refreshes its paper estimate and flags product ranges that
spill onto another sheet. Each request supplies the whole line-printer
file. The preview represents one-sided printing with 60 rows per sheet.
Each product range starts on a fresh sheet.

A line feed (byte 10) closes one row, including a blank row. Any other
byte except form feed is row content. A final row without a line feed
still occupies one row. A form feed (byte 12) closes a section and forces
one sheet even for an empty section. A trailing form feed adds no further
sheet. The empty file needs no paper. These rules accept arbitrary binary
fragments and CRLF breaks. They assume preformatted rows with no wrapping.

## Result and merging

The six entries are the form feed count, total sheets, number of sections
over 60 rows, tallest section in rows, and summaries of the first and last
sections. Each edge summary gives the number of line feeds and a Boolean
for a pending final row. For example, `b"A\n\f\fB"` needs three sheets,
including the forced blank between the two form feeds. Its result is
`(2, 3, 0, 1, (1, False), (0, True))`.

Only the left fragment's last section and the right fragment's first
section meet at a cut. Add their line feeds. The pending flag comes from
the right section if it contains bytes, or from the left otherwise.
Remove the two old sheet and overflow contributions and add the joined
one. The left tail was open. The joined section inherits the right
head's form feed if present. Joining cannot reduce the height below
either old height, so the two old peaks and the joined height suffice.
This reconstructs the exact summary of concatenation at any split and
makes the merge associative.

## Workload and control

The queue starts empty. Five independent catalogues each have four drafts,
with 10 to 15 ranges per catalogue. Each revision regenerates at least
half of the ranges. The third draft also reorders two neighbors. Catalogue
changes replace every range. The generator supplies only complete files.

The scanner splits on form feeds and counts line feeds in each section.
The manual control searches and counts within the original byte buffer
without copying sections. It keeps only the previous complete file and
answer for immediate repeats. Both process changed files in linear time.
The merge takes constant work on fixed-size summaries. A general print
engine with fonts, wrapping or duplex imposition needs different rules.

Run `python3 -B check.py` with Python 3.10 or later. The checks use a
bytewise printer simulation, both seeds, short exhaustive three-way splits,
sheet boundaries, arbitrary binary inputs and retained replies.
