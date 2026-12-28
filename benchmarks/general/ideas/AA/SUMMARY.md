# Finding exact checkpoints in a history of clipped updates

A bin holds up to 100 units. Any excess spills out. Five consecutive deliveries of 20 to 32 units must fill it, even if it started empty. A final adjustment can add or remove up to six units. To find the final count, start at 100 and evaluate only that adjustment. Neither the starting inventory nor the exact delivery sizes can affect the answer.

## Working backward

Each update row covers a range of integer keys and adds a signed amount to each affected counter. Clamp the result to the interval from zero to capacity after every row. Order matters. Starting at zero, removing 100 units and then adding 100 leaves 100 in the bin. Adding the changes together first would leave zero.

The method needs cheap, sound bounds on each change. Scan backward. How much stock must the bin contain before the scanned rows to end full? With no rows scanned, the answer is 100. For each earlier row covering this key, subtract the smallest possible addition. A requirement of zero or less proves the result for every initial count. This works because clipping preserves the test that a sum reaches a positive threshold within capacity.

To prove the bin ends empty, start with a maximum allowed count of zero and subtract the largest possible addition. A requirement at or above capacity guarantees zero. A minimum above 100 or a maximum below zero is impossible. If both tests fail, try once more to prove the state just before the row that ruled out both limits. Replay includes that row. A second failure or an exhausted search budget sends the key to sequential replay.

## Setup and limits

The search in `experiment.py` reads up to 64 rows backward from a stable snapshot with random access. Each query sorts its distinct keys, uses binary search to locate affected ranges and removes resolved keys from the active list. A final lookup per request restores order and duplicates. No cache needs warming and identifiers can change between snapshots. Extra storage scales linearly with the number of distinct keys. Removing keys can shift a quadratic number of list entries, so this representation suits small request sets.

Updates must use exact integers and independent counters. The adjustment for a row and key must be deterministic, independent of the running count and safe to skip. Only final values may matter. Transfers between bins or a requirement to record every overflow rule out this shortcut.

## Work observed on synthetic histories

Each case combined three snapshots with ten requests each, covering eight distinct keys out of 1,048,576 per snapshot. Direct replay avoided evaluation if the bounds gave an exact change or forced a limit from the current state. Each remaining evaluation performed twelve periodic tests.

With one uncertain final row affecting two keys, direct replay made 1,590 evaluations in 12,513 row visits. The backward method inspected 33 rows and made six evaluations during three replay visits. A forward scan of the last 64 rows tracked possible state intervals and saved the latest point where both ends agreed. It also made six evaluations, with 198 total visits. All three returned the same ordered values.

Another uncertain row on one key exposed the retry limit. The backward method needed 211 evaluations against nine for the forward scan. With 100 small positive updates, the 64-row search added 1,536 range matches without avoiding any of the baseline's 1,803 evaluations. These observations depend on the histories. The guarantee is that a proven checkpoint preserves the final answers.

## Other applications

The batch variant in `trial.py` seeks one checkpoint shared by all requests and restarts the two tests independently. It previews selected pixels after masked exposure edits, reconstructs queue depths from arrivals and service, and restores scroll positions across panels with different line wrapping. An adverse image case uses low-contrast edits whose bounds span both signs.
