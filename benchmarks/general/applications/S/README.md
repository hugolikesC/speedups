# A cover shortlist during photo import

A catalog editor needs twelve square cover candidates as soon as a
collection of product photos opens. Embedded ratings and image dimensions
are already available. Edit metadata arrives later, one folder at a time.
The contact sheet must stay ordered after each refresh.

## Inputs

`cases(seed)` builds three folders of 180 to 300 synthetic photos each.
The integer score is 1,000 points per star, plus the whole percentage of
area retained by a square crop, plus one point per complete 100 pixels of
the shorter edge up to 40 points. A rejection subtracts 10,000 points.
A 6,000 by 4,000 image with three stars scores 3,106. Images from the
same camera with the same rating can tie.

The payload contains only initial scores in import order, the number
of visible places and four batches. An empty first request asks for the
initial page. Each subsequent batch supplies the changed scores from one
folder's sidecar files. These model revised stars, rejection flags and
saved square crops. An image receives at most one revision in this short
session. The ranking code also supports repeated revisions across batches.

## Maintaining an exact answer

`special(initial, k)` copies the scores. Each `apply(batch)` takes a tuple
of `(ID, replacement score)` pairs with distinct IDs, applies them all
and returns the leading k IDs as a tuple. Higher scores come first.
Smaller IDs win ties.
An ID is the zero-based position in the original collection.

On the first request the implementation selects the leaders and up to
half as many reserves, rounded up. It starts with ascending IDs and uses
stable selection with a heap for small shortlists or a full sort for
large ones. It keeps the selected IDs and the rank of the last one.

During a refresh, compare each edited image with that previous cutoff,
including the ID tie break. Add or remove its ID accordingly. Every
unedited outsider remains below the cutoff. If at least k candidates
remain, sorting just this set gives the exact page. Retain the best
candidates up to the original limit. When fewer than k survive, select
again from the entire collection. A batch touching at least half the
collection goes straight to full selection.

For example, suppose IDs 0 through 3 tie above all others and two places
are visible. The reserve is ID 2. Demoting ID 0 gives the page 1, 2.
Demoting ID 1 next exhausts the reserve, so a fresh selection brings in
ID 3 and the page becomes 2, 3.

The reserve size and rebuild threshold are heuristics. A short session
still pays for the initial score copy and selection. Repeated demotions
can cause repeated scans. The model assumes fixed IDs and supplied scores.
Reading images and parsing metadata are outside the ranking job.

Run `python3 -B check.py` on Python 3.10 or later. It compares each answer
with a full sort, interleaves independent instances and checks saved
replies, exact types, ties, empty batches and score boundaries.
