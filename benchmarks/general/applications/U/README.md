# Dispatching short print orders

A carton factory reviews its queue of label runs before releasing work to
six to ten interchangeable presses. The dispatch board shows two orders
per press. Each order keeps its original queue position as its ID.

The score is estimated minutes of work still needed for printing and
finishing minus minutes until truck pickup. A higher score means less
slack. A positive value means that even an immediate start would miss the
pickup under the current estimate. Equal scores favor the smaller ID.

## One planning session

`cases(seed)` returns one job with initial scores, a display size and four
requests. Printing takes 2 to 12 minutes per lot. Lots use five material
types and ship in eight pickup windows.

1. An empty update requests the opening list before any corrections.
2. One material needs extra handling time.
3. The dock swaps the first two pickup windows.
4. Several rush orders move from later trucks to the earliest pickup.

Each update supplies replacement scores, including the effects of prior
revisions. All deadlines share a fixed planning time. The list is a
priority recommendation. The model does not assign specific presses or
simulate work completing during the review.

## Manual implementation

`special(initial, k)` creates an independent board. Each call to
`apply(batch)` returns a tuple of the leading k IDs after the whole batch.
Each ID can occur at most once per batch. For example, with scores
(3, 5, 5, 1) and k equal to 2, the opening answer is (1, 2). Raising ID 2
to 6 and ID 0 to 5 changes the answer to (2, 0).

For n orders, the integer key is ID minus n times the score. Ascending keys
give the desired order, and the remainder modulo n recovers the ID. The
board stores every current key and keeps up to twice k leaders as a reserve.

The last retained key is a cutoff. Every unchanged order outside the reserve
ranks below it. Filter the old leaders to remove changed keys and add every
replacement at or above the old priority cutoff. If k candidates survive,
they contain the entire new answer. Otherwise rebuild from all current
keys. An update wholly below the cutoff still changes the stored keys.

The first request and any rebuild include a full selection. For a large
candidate list the board builds a heap and extracts at most twice k keys.
For at most four times the reserve capacity it sorts the candidates.
A batch of b edits without a rebuild examines at most b edits and twice k
old leaders before selection. Storage is linear in n. Broad changes to
urgent orders can exhaust the reserve repeatedly.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare
every reply with a stable full sort, including tied scores, empty updates,
separate boards and earlier replies after later edits.
