# Choosing four museum captions to proofread

A museum presents travel posters on gallery displays. Each display has
a separate heading and room for four body lines of 32 characters each.
Staff want the four captions that would hide the most words. Ties follow
the order of the gallery walk. If fewer than four overflow, the remaining
places go to routine checks. Each reply pairs the display number with
its complete proposed label, including the text that would be cut off.

## Resolving a label

The setup contains three tuples indexed from zero.

* Catalogue entries hold a title, a short body and optional extra text.
* Each gallery selects the short version with 0 or the expanded version
  with 1. Any extra text follows the short body after a space. Without
  extra text the two versions are identical.
* A display specifies its exhibit, its gallery and an optional local
  body. A local body replaces the catalogue body and keeps the title.

Each frame gives indexed replacements for these three tables in the
same order, then a walk of at least four display numbers. Replacements
apply before the walk. The title and body are separated by a newline.
Body words use single spaces, fit within 32 characters individually
and wrap greedily without hyphenation. The example uses fixed-width
text and assumes the heading fits its own space.

The nested queries build a short label, extend it on demand and resolve
each display through its current gallery or local override. Several
displays can ask for the same exhibit. If a gallery switches to expanded
labels before extra text is available, the visible label stays unchanged
but a later addition can now affect that gallery.

The returned labels feed directly into `map`, which counts words on
each wrapped line. The `then` stage totals words after line four.
The `top` stage chooses four positions, which are converted back to
display numbers and full labels. Identical labels can share a layout
and different texts can have the same word counts per line.

## Two editing sessions

Both sessions have 48 exhibits, eight galleries and 96 displays.
Local edits revise one record at a time with occasional policy or
placement changes. Turnover revises twelve records, flips a gallery
setting, replaces half the placements and varies the starting gallery.

The direct path resolves each walk afresh, lays out each distinct label
once per frame and uses a stable sort. Tracking reads, flattening edits
and maintaining a ranking can cost more than this short calculation,
especially during turnover. The nested index keeps its own reuse policy
across the different map strategies.

With the package available, run `python3 -B -S check.py`. The checks
include an eight-frame hand example and a separate standard-library
wrapping reference for both sessions.
