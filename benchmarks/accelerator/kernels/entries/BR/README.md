# Repairing a stable top k across tied scores

A stream maps integer keys through a score and a second transformation. It returns either all transformed values in request order or the positions of the k highest values. Equal values favor earlier positions. Repeated keys share computations and keep their separate positions.

## Reuse across frames

The source cache holds the final value for each key, negated for ranked streams. A separate cache maps raw scores to transformed values. Watched computations record the fields actually read and a reverse index of their readers. A real field change invalidates all its readers and removes their previous dependency edges. Unchanged reads imply the same branches by determinism. A recomputation records fresh dependencies even when the final value stays the same. All changes take effect before callbacks run.

An unchanged retained layout can reuse its reply when no source is invalidated. For sparse invalidation in a ranked frame, the first repair builds a key-to-positions index. Each affected key is evaluated once. Only changes to final values reach the ranking step. For reordered layouts the kernel gathers values in the new order and compares equal-length arrays in blocks of 64.

## The cutoff includes position

A stable sort retains k positions and a reserve of `min(64, max(8, k // 8))` more, limited by frame size. It stores positions and their negated scores in parallel. Within each equal-score interval the positions are increasing. Two binary searches find that interval and a third locates the position inside it. This avoids walking a long tie or building a pair for each comparison.

Freeze the last retained score and position before a repair. Each position changes at most once. Its old pair determines whether to remove it and its new pair determines whether to insert it. The cutoff stays fixed even when its owner moves. If the entire frame is indexed, keep every position. Otherwise every omitted position after repair ranks strictly behind every retained one. Trim any excess only after the batch. If fewer than k remain, sort afresh.

For example, with 16 equal values and k of 6, the list begins with positions 0 through 13. Promoting position 15 puts it first and displaces 13 from the reserve. Demoting 15 below the tie leaves positions 0 through 12, enough to return 0 through 5 without inspecting the omitted positions.

A score change that stays in the same slot updates only its score. Edits confined to the reserve leave the immutable reply intact. This separation of the visible cutoff from the retained cutoff can also serve a runtime that already supplies changed positions.

## Costs and limits

For n items, repair at most `min(64, max(1, n // 32))` changed positions. Denser changes or size changes use fresh selection. With m indexed positions, each repair takes logarithmic comparisons but may shift O(m) references. Replacing a reply costs O(k). A fresh sort takes O(n log n) worst-case work. Layout equality, gathering and initial position indexing can each cost O(n). The thresholds are heuristics.

With capacity C, F fields and D retained key-field edges, persistent space is O(C + F + D). Each cache keeps at most C entries. Overflow keeps leading distinct frame keys and the most recently inserted post inputs. Frames longer than C are processed without retaining their layout. Zero capacity allows reuse only within a call. Invalidation visits changed fields' readers and all edges of invalidated keys. Overflow can rebuild the reverse index. Temporary entries can cover the full frame and its dependencies. These bounds assume ordinary dictionary costs and exclude callback and large-integer costs.
