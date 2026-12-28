# Reflowing callouts beside illustrations

This application uses the schedule operation from target BE to lay out
captions in an illustrated assembly guide. Each diagram has its own vertical
margin for callouts, called a rail. Its initial value is the top inset.
Each caption has an anchor height measured down from the top and a box
height including three units of clearance. Its bottom is the greater of
its anchor and the preceding bottom, plus its height.

For example, a rail starting at 6 with boxes (10, 14) and (18, 25) emits
24 and 49. Removing the first box puts the second bottom at 43. Every
version returns all bottoms in reading order and the final bottom of
each rail. An empty rail returns its inset. Overflow is allowed. There
is no automatic page break or interaction between adjacent diagrams.

## Editing sessions

* Ordinary sessions contain 24 to 32 diagrams with 9 to 14 captions each.
  An editor inserts or deletes notes or changes a caption's line count.
  Each of 26 to 34 edits refers to the current document.
* Adverse sessions contain four chapters of 12 to 15 diagrams with 5 to 8
  captions per diagram. Each of four selections spans two or three whole
  chapters. Five spacing previews per selection replace all boxes in the
  selected chapters, including unchanged anchors.

The events follow diagram order and then anchor order. Edits therefore
affect consecutive records. Large style changes touch many independent
rails at once. Searching separately for each rail can repeat work across
the same region, even when each rail has only a few boxes.

## Specialist

`special` checks the initial ordering by rail and verifies each incoming
block against its two surviving neighbors. For an ordered splice, it resets
the affected range of rail states, restoring the first rail's surviving
prefix from the preceding emission if needed. Only the last affected rail
can have a surviving suffix. A binary search locates its end. The specialist
replays the replacement and that suffix and splices the new emissions into
the saved sequence. It uses full replay from the first ordering violation
onward. All decisions use only the current edit and the history so far.

Even a one-word correction can replay the rest of a rail after its layout
has already stabilized. Resetting an interval can also touch empty rails.
Moving list entries and copying the full output tuples remain necessary
costs of this implementation. No state is shared between jobs.

Run `python3 -B check.py PATH/TO/trial.py` with Python 3.10 or later. It
compares all four implementations on both seeds and on small splice cases,
including empty histories, reordered slots and the upper slot boundary.
