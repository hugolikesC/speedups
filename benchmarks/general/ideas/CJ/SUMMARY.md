# Reusing row results across edits, undos and branches

A drawing editor stores one shape per row. Dragging a shape changes its bounding box. The other boxes stay valid as long as the scale and row positions stay fixed. Suppose a user moves one shape on each of 32 pages of 32 shapes. Every page changes. Only 32 of those 1,024 boxes need new coordinates. Repairing the pages copies 2,048 answer references.

## What makes reuse safe

Each job maps a deterministic function over an ordered snapshot. The function must always return a result, have no side effects and depend only on the row, its absolute position and fixed options. Rows, options and results must remain immutable. A new program object signals any change to the function or options. Reading a mutable style sheet inside a renderer could leave stale output.

The first job evaluates every row. The engine retains the previous program, input and answer. A new program or row count triggers another full evaluation. Repeating the same snapshot with the same program returns the saved answer immediately. Other jobs compare corresponding pages, sharing the answers for identical pages.

The snapshot builder copies each touched page into a list once per batch. For each write, it compares the new row with the original row by object identity. It sets a bit for a replacement and clears that bit if a later write restores the original object. Each changed page gets a fresh identity token, its parent's token and the final bit mask. Tokens keep no links to older pages.

A mask describes exactly one transition. Two independent edits start from (1, 2). One produces (3, 2) and the other produces (1, 4). Applying the second mask to the first result would give (3, 4) for the identity function. The engine therefore trusts a mask only when its parent token matches the saved page's token. After a fork, undo or skipped edit, it compares row identities wherever this check fails.

## When to rebuild

The engine shares pages with no changes. If at most half the rows differ, it recomputes the marked slots in a copy and freezes it as a tuple. Once a majority differ, it stops checking and recomputes the page. Each reused answer belongs to the same row object at the same position under the same program. Previously returned answers stay valid.

For a fixed program and row count, this rule bounds the number of calls. A page with m changed rows costs m calls to patch. A rebuild requires a strict majority of changes, so the page can contain at most 2m − 1 rows. With the page size capped at 32, the highest ratio is 31 calls for 16 changes. Even with zero calls, a fresh snapshot of the original row objects can require an identity check at every position.

## What the demonstration counted

The three examples in `experiment.py` render text, compute drawing bounds and total orders with tax. Each ran ten jobs of 1,024 rows. Recomputing every row took 10,240 function calls per example. The engine made 4,137 calls, including the first job and an option change. Every ordered result matched the direct pass. Changing 17 rows on every page required all 1,024 calls.

Each example also required 192 page comparisons, 99 parent checks and 608 row comparisons. Repairing 35 answer pages copied 2,240 references. The producer processed 585 writes and created 132 page tokens. Cheap functions may cost less to repeat than these checks and copies. A consumer requiring a fresh flat array also pays to copy every result reference.

## Applying the idea to sequences

A separate experiment in `trial.py` reuses prefix and suffix summaries around an edit position. It counts unmatched parentheses in text, tracks a route's endpoint and heading, and reports covered and double-booked hours in a roster. All three programs combine adjacent ranges in order using an associative operation. Scattered roster changes test the cost of moving the split over long distances. The algorithm switches to a segment tree when that work would exceed its budget.
