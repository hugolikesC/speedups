# Photo export metadata preflight

A photo editor needs to know how many selected images can be exported
with a title, caption and keywords. The library sends a complete binary
metadata snapshot after each batch of edits. It supplies no change list.

Each photo occupies two bytes. Bit 0 of the first byte marks selection,
bits 1 through 3 hold a star rating and the upper four bits hold a color
label. Bits 0, 1 and 2 of the second byte indicate a title, caption and
keywords respectively. Other bits are ignored. Every byte value is valid.

## Result and composition

`scan(data)` returns `(length, first, last, even, odd)`. Length is in bytes.
The first and last bytes are integers, both `None` on empty input. Each
count tuple gives the numbers selected, missing a title, missing a caption,
missing keywords and ready for export. Only selected photos contribute.
One photo can lack multiple fields. For example, bytes 1, 7, 1, 5 describe
two selected photos. The second lacks a caption, giving even counts
`(2, 0, 1, 0, 1)`.

The even counts describe complete records starting at byte zero. An
unpaired final byte contributes nothing to these counts. The odd counts
describe complete pairs starting at byte one so an input chunk can begin
halfway through a record. Each scan uses packed integer masks with one
selection bit per byte to count the fields independently.

When merging adjacent chunks, every pair lies in the left chunk, lies in
the right chunk or straddles the cut. An odd left length swaps the right
chunk's two parities. The crossing pair starts at the last byte of the
left chunk, so its contribution goes to the opposite parity from the
right chunk's start. Empty chunks are identities. This counts every pair
exactly once for any grouping of chunks.

## Sessions and online updates

The synthetic session moves from importing batches to rating nearby photos,
then tagging selected photos across albums by color. The editor removes
unreviewed bursts and returns to an older album to finish captions.

`special().apply(data)` keeps only the previous snapshot and summary. An
identical snapshot reuses the answer. An append needs just a tail scan and
a merge. For sufficiently large snapshots whose lengths have equal parity,
the reader compares progressively smaller blocks at both ends down to
128 bytes. It subtracts the old middle's counts and adds the new middle's
counts, including the pairs crossing each boundary. Both scans start at an
even offset and the unchanged suffix keeps its alignment.

Small inputs, parity changes and broad edits can require a full scan.
Comparing matching ends can itself read the entire snapshot. The worst
case uses linear work and memory. Merging two summaries takes constant
space and work for the supported sizes.

Run `python3 -B check.py` on Python 3.10 or later for scalar reference,
composition, split-record, binary input and independent session checks.
