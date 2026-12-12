# Two banks for a pipeline

Can every processing stage write to one of two memory banks while using the opposite bank from every immediate predecessor? A stage that reads several inputs must satisfy **all** of those links. A single contradiction rules out the assignment.

Run the independent checks with the Python 3.10+ standard library. The second command also measures fresh, isolated calls over nine rounds.

```sh
python3 -B check.py
python3 -B check.py --seed 0 --time
```

## One request, two traversal orders

Each input is an immutable table of outgoing links indexed by stage ID. Pipelines already store these links to dispatch work after a stage finishes. Table construction is outside the request. All three methods receive the same table, start at stage 0 and allocate their own colors and worklists on each call.

The ordinary implementation colors a whole breadth-first frontier at once. The two resumable implementations share a loop and use opposite ends of a deque. Each full block removes 64 stages and checks at most 192 links. The first block also initializes at most 30,174 bytes of colors. The last block returns a Boolean. Closing a suspended search discards only its private state.

All stages are reachable from 0. Once its bank is chosen, each directed path forces alternating banks along that path. Both orders assign a bank on first discovery and reject any edge joining equal banks. If traversal finishes, every constraint holds. Flipping every bank preserves the constraints, so fixing the first bank loses no solution. The reachability assumption matters for other inputs.

## What changes

Nine binary splits feed nine merges. Each segment has 9, 11, 13 or 15 links, so all paths to a given layer have the same parity. Two checks each join three paths of length four. Rewiring two outgoing links changes the lengths to three, five and four. The first two now disagree with the third about the bank of the join. Both invalid inputs change exactly two rows and preserve every stage’s incoming and outgoing degree.

| Input | Change | Queue yields | Stack yields |
|---|---|---|---|
| n-bank-a | Check fed by opposite halves of split level four | 9 | 353 |
| n-bank-b | Check fed by the final output | 376 | 3 |
| n-bank-c | Both checks intact | 376 | 376 |

These counts are for seed 0 with 24,110 stages. The check uses a separate topological pass that propagates both possible path parities. It also compares against exhaustive assignments on 341 small graphs and interrupts one search while another remains live.

## Work bounds for any seed

* **A** reaches both early feeds within 60 links. The queue detects a conflict while expanding distance 64 or earlier. At distance $d$ from 1 through 64, the splitter contains at most $2^{\lceil d/9\rceil}$ stages because successive forks are at least nine links apart. Including the root and 12 early check stages gives at most 2,555 removals. The stack must finish one root half before the opposite feed can disagree. That costs at least 766 private hubs and 1,022 × 8 intermediate stages, or 8,942 removals.
* **B** lets the stack follow one uninterrupted descent to the final output, with at most 1 + 18 × 15 + 24 = 295 removals including both checks. The output lies at least 162 links away. The queue must finish all splits and the first merge level by distance 150. That covers at least 1,279 hubs and 1,534 × 8 intermediate stages, or 13,551 removals.
* **C** requires both orders to examine every link. Running both can duplicate almost all the work. The ordinary method also avoids suspension overhead.

Thus the stack removes over 3.49 times as many stages in A, and the queue removes over 45.9 times as many in B. Elapsed time also depends on initialization, locality, early cancellation and how much work each traversal receives.
