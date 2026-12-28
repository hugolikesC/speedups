# Bounding boxes for a vector poster editor

The editor uses the AR `geometry` operation to rebuild the list of object
bounds for hit testing. Each snapshot is an ASCII export in paint order.
Each line contains an object ID followed by integer x and y coordinates
for every vertex. The result preserves every snapshot and every row in
order. Each answer contains the ID, minimum x and y, then maximum x and y.
These are bounds of polygon vertices. Stroke widths and effects are excluded.

## Two editing sessions

Both sessions start with the same poster of 82 to 96 rectangles, triangles
and arrows. Both include the initial view and the same number of updates.
The generator uses integer coordinates and an LF after each record.

* **Ordinary** simulates four drag gestures with four or five updates
  each. Each gesture moves a group of one to five consecutive layers
  and keeps the other layers in place. The next gesture starts from
  the edited poster.
* **Adverse** resizes the entire preview. Each update multiplies every
  original coordinate by the new scale and rounds down to a whole pixel.
  The scale increases by 7 to 18 parts per thousand of the original size
  per update.

The object list stays in paint order throughout. A local drag typically
changes an interior run of lines. This breaks the overlap used for
appended records and scrolling windows. The AR row cache can still
reuse identical lines. Rescaling can change
most of the rows at once, leaving little for that cache to reuse.

## Specialist

`special(payload)` compares each export with its immediate predecessor.
Equal exports share the complete immutable result. For a changed export
it verifies disjoint blocks of equal bytes from both ends, halving the
block size down to 16 bytes. It trims the matching regions to complete
lines and counts line breaks to select the old answers. It parses the
remaining middle and assembles the three parts in order. The two ends
are checked separately so a change in the length of a coordinate can
move the following records without invalidating them.

A short input or a mismatch at both outer 16-byte blocks triggers a full
parse. Scattered edits can also force a large middle to be parsed again.
Block comparisons, temporary byte slices, newline counts and copying
result references all cost work. There is no separate dictionary of past
lines. Reuse requires pure row computations and exact shared bytes. The
specialist also accepts a missing final LF, duplicate IDs and empty exports.

Run `python3 -B check.py /path/to/trial.py` with CPython 3.10 or newer.
The check compares complete values and types for seeds 1 and 2, then
exercises edits, repeated records, line endings and retained answers.
