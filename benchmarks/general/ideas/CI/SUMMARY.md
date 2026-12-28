# Deciding whether a changing total reaches a threshold

Can at least three warehouses each supply a complete kit? Four qualified at the last check. One has since reported new stock. The three unchanged warehouses still suffice. A stock change at another of the four leaves only two confirmed suppliers. Now at least one row needs a fresh check. Counting only the latest change would wrongly assume that three suppliers still qualify.

## Keep an interval for the total

Start with N immutable rows at fixed positions. Each row independently contributes an integer from zero to a known bound B. A request replaces rows in order, then asks whether the sum reaches an integer threshold. The last write to a position wins. Return one Boolean per request.

Keep the sum of the known scores as a lower bound. Add B for each unknown row to obtain the upper bound. Replacing a known row removes its contribution and marks it unknown. Replacing an unknown row leaves both bounds unchanged. Return true if the lower bound reaches the threshold and false if the upper bound falls below it. Otherwise, score one unknown row, tighten the interval and repeat.

Scoring must be deterministic, free of side effects and defined for every valid row. Every row change must be reported. Changing the kit specification, for instance, can invalidate all warehouse scores at once. Callers who need the exact total or a complete list of qualifying rows cannot rely on an early decision.

## Why evaluation order matters

The ordered method in `experiment.py` copies N row references and starts with no scores. It stores the prefix it has explored. A min-heap tracks invalidated positions in that prefix. If a batch invalidates a score and its edit count reaches half the prefix length, a backward scan rebuilds the pending indices as a stack. The next evaluation takes the lowest pending index across both structures before extending the prefix.

Heap operations cost O(log N) in the worst case. Rebuilds together visit at most twice as many positions as there are edits. An explored prefix of length F needs at most 2F logical entries for scores and pending indices combined.

Two bounds hold for this ordering. Each earlier score is known when a row is scored. The interval is therefore at least as tight as a fresh left-to-right scan would have at that position. If the answer is still uncertain, the fresh scan must also visit that row. Each row version is scored at most once. Count distinct edited positions within each batch and sum those counts. Adding N gives an upper bound on evaluations across all requests.

## What the demonstration counted

Each synthetic stream had 128 rows and 64 questions. The inventory stream included 504 edits. A fresh scan stopping as soon as the answer was certain made 3,375 score calls. Maintaining an exact total took 128 initial calls and 504 updates. The ordered method made 311 calls and answered 26 of the 64 questions without scoring any row. All answers were checked against a full sum.

Those 321 avoided calls relative to maintaining the total came with 654 extra threshold comparisons and 510 heap operations. Cheap scores may not justify that work. With 63 qualifying rows among the first 127 and a threshold of 64, the last row decides. When every row was replaced on every refresh, all three methods made 8,192 calls.

## Other applications

Three programs in `trial.py` ask whether wrapped paragraphs reach a line budget, enough crews can finish their jobs by their deadlines, or enough sensor traces show large average changes between consecutive readings. An adverse case replaces every crew schedule on each refresh.

These programs use a first-in, first-out queue and switch to a direct scan when the batch contains at least N edits. The queue can discover stable evidence while frequently edited rows wait. It can also visit more rows than a fresh scan. If only the first row qualifies and it changes, the queue may check all other rows before returning to it.
