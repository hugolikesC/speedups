# Animation render queue and review holds

An animation studio combines requests for working shots and shots selected
for the current cut. The render desk prints a ticket for each request.
Artists can place a hold in either the shot notes or the notes for a
shared background. The desk separates tickets ready for rendering from
those awaiting review and highlights every hold on the printed ticket.

## From a request to a ticket

A payload contains initial field pairs and a sequence of refreshes. Each
refresh supplies field replacements or additions and an ordered tuple of
requests. Apply all changes first, even when the request list is empty.

A request pairs a desk slot with either `proxy` or `full`. The slot names
a revision. The revision supplies the first and last frame, background
key and shot notes. The background key supplies a version and its notes.
Frame numbers are nonnegative and inclusive. Full renders have four
extra source frames available after the cut.

1. `watch` resolves the slot, revision and background. Switching a slot can
   change which background matters. Several shots can share a background.
2. The first `then` plans the frames. A proxy samples every fourth frame
   starting at the first, through the last sampled frame within the cut.
   Full renders add four frames at both ends, stopping at zero on the left.
3. The second `then` formats the revision, mode, range, stride, frame count,
   background version and both notes. Two slots pointing to the same take
   can produce identical tickets.
4. `search` scans those complete strings. A hold begins at a word boundary
   with `HOLD[`, then two to five uppercase ASCII letters, a hyphen, three
   digits and a closing bracket. For example, `HOLD[FX-007]` blocks the
   job. Searching the final text places highlights correctly even when
   the header length changes.

Every refresh returns two ordered tuples, ready first and waiting second.
Each entry preserves its original zero-based position, ticket text and
all matches in order. A match contains the review code and half-open
character offsets of the whole hold. Duplicate requests remain separate.

## Traffic and costs

Local refreshes revisit a reel while editors update the cut, revise notes,
change backgrounds or reorder requests. Turnover brings a new reel with
new revisions into the same slots on each refresh. Each stream has 16
refreshes of 36 requests. Repeated tickets can reuse both planning and
search results. With new material, tracking reads, hashing text and
constructing matches can cost more than fresh formatting and scanning.
The direct path uses a compiled expression and ordinary Python iteration.
