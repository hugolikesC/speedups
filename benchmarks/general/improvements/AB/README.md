# Grow an ordered index only as far as a query reads

A warehouse has 1,024 lots. Only row zero belongs to bin 7 and it holds
five units. A quote for two units can finish after inspecting one label.
Learning that the other 1,023 rows belong elsewhere is unnecessary. Even
moving row one into bin 7 leaves this quote valid. A larger order can
resume the search at row one and see the change.

`improved(payload)` handles online queries over fixed rows and editable
integer group labels. Each request applies all assignments in order before
asking for matching subscribers, a FIFO quote, or the nearest vehicle.
All state belongs to one call. The algorithm never looks ahead.

## Two boundaries per group

The ordered list contains exactly the current matching positions strictly
below a discovery boundary. Initially both the list and the covered range
are empty. A query consumes known positions first. Each new match extends
the boundary through that row before the consumer sees it. Exhausting the
search sets the boundary to the row count N. A move patches the source and
destination lists independently by binary search, only where the position
is covered. Elsewhere the next search reads the current label.

A separate boundary records how much of the input justifies the last
reply. It can be shorter than the discovered range. A filled order ends
at its last pick. A zero Manhattan distance ends dispatch because no
later row can improve it and the earliest equal distance wins. Other
replies need the entire range, except that a zero event mask always
returns an empty tuple. Rows and their ordering stay fixed, quantities
are positive and quotes consume no stock.

These rules prove the reuse test. Every edit below the reply boundary
that adds or removes a member invalidates the saved reply. All other
edits preserve its ordered input or affect only rows after an irrevocable
decision. The same argument can therefore reuse that immutable reply.
This still works after later indexing makes the whole group available.
Earlier outputs remain in request order.

## Paying for discovery

1. Fill and dispatch start with native equality searches over disjoint
   ranges per group. A list or tuple of labels is borrowed until the first
   effective edit, which copies N references. Other iterables are materialized.
2. After 3N direct positions, the next required extension builds a mutable
   byte column. Nonzero notifications start with this filter because they
   require all members. A small sample selects the lowest varying byte,
   defaulting to byte zero. Signed 64-bit packing uses a temporary 8N bytes
   plus conversion buffers. Wider integers use shifts in Python. Each edit
   updates the selected byte. Equal labels always have equal tags, and
   every hit is checked against the full current label. After
   `max(24, N // 64)` false hits in one extension, direct search resumes
   immediately after the last rejected row.
3. The filter gets 256N work units. Each byte position costs one, each
   false hit adds 128 and each fallback position costs 32. On the next
   needed extension after this budget runs out, a single ordered pass
   finishes every group and retires the filter. Each row is appended only
   if it lies outside its current group's covered prefix. This preserves
   ordering and uniqueness, including during a partly answered query.
   Subsequent moves also create newly populated groups.

The thresholds are heuristics. Each stage can overrun by at most one
extension of at most N positions. Each position costs at least one unit.
Thus for N positive, direct and filtered discovery cover fewer than
4N and 257N positions respectively over the whole call, followed by at
most N positions in the completion pass. This loose bound excludes
conversion, candidate comparisons, application work and maintenance.

## Comparisons and limits

* **Direct** can also stop at the first lot in the example, after copying
  all labels. The **bounded demand-built reverse index** searches all
  1,024 positions to certify a small group. The **byte column with sparse
  edit overlay** converts 1,024 labels and searches the full byte range.
  Here the new method inspects one label without a copy.
* In the aligned-label test, 512 distinct labels are consecutive multiples
  of 256. For 32 distinct notifications both filters convert 512 labels
  and search 16,384 logical byte positions. The low-byte overlay checks
  16,384 full labels. Selecting the second byte gives two candidates per
  target, hence 64 checks including 32 false hits. Sampling and mutable
  storage cost extra. This example deliberately defeats low-byte filtering.
* For U distinct cold targets the two demand-built alternatives can scan
  UN positions. The **full reverse index** already limits construction to
  one pass. It can win decisively when many targets are queried. Our staged
  approach postpones this commitment and keeps sorted lists, avoiding the
  overlay's repeated sorting of notification and quote sets.

At most N member positions and O(N + U) auxiliary storage are retained,
excluding inputs and replies. Each effective move can require two binary
searches and linear shifts in the affected lists. With expected constant
dictionary access and fixed-width arithmetic, total work is
`O(N + Q + E log(N + 1) + S + R)` for Q requests, E assignments, S shifted
positions and R member visits during answer construction. Unbounded
integer operations can cost more. Dense groups with repeated front edits
can make S proportional to EN. An unordered set is particularly attractive
for dispatch in that case. Poor sampling, a short job ending just after
promotion, or a few scattered matches can leave setup and Python bookkeeping
unpaid. The work bounds imply no elapsed-time advantage.

The same prefix rule can page through the first eligible applications
in a queue after category edits. A page that fills needs only its last
accepted position. Reordering rows or editing eligibility fields requires
additional invalidation. Binary search, byte filtering, memoization and
incremental indexing are established techniques. The transferable choice
here is to track query dependencies separately from discovery progress.

## Verification

Run `python3 -B check.py trial.py competitor.py` with the two reviewed
source paths. The check compares all five methods with a fresh scan,
including nested types, order, ties and input preservation. The 48 jobs
cover both visible seeds, mixed edits, wide signed labels, collisions,
dense front moves and promotion during a quote. All 1,928 replies per
method agreed for canonical row positions from zero through N minus one.

A separate diagnostic checks Python's negative subscript convention.
After notifying subscribers 1 and 2, moving row `-1` away should leave
subscriber 1. Direct and this implementation return 1. The full and
bounded indexes return 2 and the overlay returns both. Use nonnegative
positions for comparisons across all implementations.
