# Keeping the best k items after scores change

A dashboard receives a set of priority changes and needs the best eight IDs immediately. It has to resolve ties consistently and preserve all earlier answers. Sorting the full table can be wasteful if only a few low scores changed. The [TopK package](../../../docs/ranking.md) keeps a few extra candidates and checks whether it can still prove who belongs on screen.

## An exact boundary that can outlive its owner

Imagine five scores of 20, 19, 18, 14 and 10. To show two winners, a simplified version of the method could keep three candidates. Let the old boundary be 18 with ties decided by ID. The boundary stays fixed while processing a batch. If the first score falls to 12 and the last jumps to 21, one score crossed down and one crossed up. Exactly three still qualify. Both winners must be among the old three or the arrivals. No other score could have crossed the line.

The same argument works if the score that defined the boundary changes. Count each edited ID once, comparing its old and new scores to the old cutoff. All other IDs keep their status. If the count falls below k, hidden IDs may matter and a new selection is necessary. If it remains high enough, sorting or repairing a small reserve suffices. The real implementation can also sort afresh when a changed batch touches at least a quarter of the table.

## Which comparison answers which question?

The [study](PLAN.md) repeats 12 development and 22 test streams from an earlier experiment. The package designer knew the original results. Each complete stream includes construction, input validation, ordered updates, all replies and engine release. There is one warmup and ten timed runs per method. The two runtimes were CPython 3.13 and 3.15 on the same machine. The figures below describe the 22 known test streams.

Against the faster of sorting the entire table and using a heap on each stream, the package won **20 of 22** on both builds. The geometric means of paired speed ratios were 9.16× and 10.10×. The best single ratios were 31.42× and 35.94×. The worst were 0.82× and 0.88×. The ratio of summed medians was 3.70× and 4.23×. Giving each stream equal weight answers a different question from replaying the complete collection once.

Against AP, the earlier algorithm with matched checks, the new package won 15 and 12 streams. Its geometric means were 1.10× and 1.06×. The ratios of sums were 0.996 and 0.945. More individual wins did not save time over the collection as a whole. Application specialists won 15 streams on each interpreter. The package's ratios there were 0.93× and 0.98× by geometric mean. These comparisons leave a reason to keep a good specialized ranking system.

## When to deploy

Look at the [first-answer tables](RESULTS.md) before using the complete-stream ratio for an interactive service. Against the faster standard control the first reply was close to a tie by geometric mean. Initializing the table and building the first reserve costs time. The advantage depends on how much work later batches can avoid.

The [independent audit](../../general/api-audit/README.md) exhausts 16,000 ordered small histories and tests unexpected errors during an update. That covers stale answers, ties and rollback. It also illustrates why a batch of low scores can still force a fresh selection.

Then check the source of updates. If a database already supplies IDs and new scores, the cost boundary here is relevant. If the caller starts with a complete file, finding new scores can dominate. On [one source history](../../general/histories/RESULTS.md), changes supplied by the caller made a vocabulary ranking around twice as fast. Finding them in whole snapshots reduced the observed gap to less than one percent.

Use stable integer IDs and change each position at most once per batch. Measure realistic distributions of ties, batch sizes, table sizes and history lengths. Include mass refreshes and a stream that ends after a single query.
