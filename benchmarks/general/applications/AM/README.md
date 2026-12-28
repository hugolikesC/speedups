# Print catalogue overflow monitor

A production editor polls a proofing board for the 24 text panels most
likely to need attention. The score is the number of lines required minus
the number that fit. A positive score means overflow, zero means an exact
fit and a negative score means spare lines. The board always fills its
requested list, even if fewer panels overflow.

Panel IDs are fixed, zero-based positions in reading order. Each poll
supplies a batch of replacement scores with at most one entry per ID.
Apply every replacement before returning the leading IDs as a tuple.
Higher scores rank first. The smaller ID wins a tie. For example, if
panel 21 holds the last visible place with three excess lines and panel
15 rises from two to three, panel 15 takes that place. An empty poll
still returns the complete list.

## Workload

`cases(seed)` models 400 pages with six panels per page. Most first drafts
fit. The remaining panels include short overruns and longer copy awaiting
revision. Of 56 polls, each has a 65 percent chance of carrying no changes.
Other polls shorten a long draft, replace one description, or change the
space available across a twelve-panel spread by one or two lines. Page
positions stay fixed. The input contains scores and updates only.

## Manual ranking

`special(initial, k)` keeps the scores and indexes each distinct score by
a list of IDs in ascending order. The first call to `apply(batch)` builds
those lists in one pass after applying the batch. Later edits use binary
search to move IDs between lists. Batches changing more than one sixteenth
of the panels trigger a rebuild to avoid many list shifts.

The last visible ID and its score define the boundary before the batch.
If every changed ID ranks below that boundary both before and after its
edit, the entire leading list stays unchanged. The index still records
the edits. Otherwise the board sorts the distinct scores and takes IDs
until it has k. Cached answers are immutable.

Empty polls take constant work after the first answer. Index storage is
linear in the panel count. A refresh sorts d distinct scores in O(d log d)
work and copies k IDs. Sparse edits can still shift many IDs in a large
tie group. The approach suits discrete line counts and may cost more when
nearly every panel has a different score.

Run `python3 -B check.py` with Python 3.10 or newer. It checks every poll
against a stable full sort, interleaves two instances and revisits saved
answers after additional edits.
