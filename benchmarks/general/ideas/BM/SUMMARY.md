# Reusing ordered scans after edits and threshold changes

An invoice engine processes charges and discounts in order. A discount applies at customer tier 4 or above. Moving from tier 4 to tier 5 leaves that decision unchanged. Inserting another charge can change the balance for the rest of the invoice. Once the next invoice opens and sets its own balance, that change may cease to matter.

For each block of records, a cache stores a certificate describing which incoming states would reproduce the observed decisions, writes and outputs. When an edit changes a branch, the engine recomputes the affected block. It can skip later blocks once their certificates accept the new state.

## What makes reuse safe

The scan runs sequentially over immutable records. A deterministic callback handles each record and may emit one immutable value. All other varying inputs pass through a fixed set of integer slots with distinct indices. The callback must finish without exceptions, side effects, hidden inputs or retained references to the state.

Before the first write to a slot, reading its value requires exact equality on reuse. A test for tier 4 or higher requires only a lower bound of 4 on success or an upper bound of 3 on failure. Intersect these bounds across tests. Keep the last write to every written slot, even if the value was unchanged. A reset to 7 must take effect on a balance of 9 even if the original balance was already 7.

Check every requirement before applying any saved write. Every read or test during replay would see either a validated input or the result of an earlier deterministic write. This preserves the execution path. Unwritten slots pass through with their current values.

## Edits and order

The implementation in `experiment.py` stores up to 32 records per leaf of an AVL tree. To combine adjacent stretches evaluated in order, omit requirements from the right child on slots the left child writes. The left child supplies those values. Intersect the remaining requirements and let later writes win.

Tree splits and joins preserve untouched subtrees. Duplicate records remain separate. The collector walks leaves in order and adds their current offsets to stored local positions. A callback that uses position to make decisions must track it explicitly in the state.

## Observed work

Three synthetic scans wrapped paragraphs, priced invoices and switched a lamp using separate on and off thresholds. Each started with 2,048 records. Both the flat list baseline and the tree ran 2,048 callbacks on the first query. The tree built 127 nodes and logged each state operation. In each workload, 18 edits allocated 320 more nodes.

Across 24 further queries, the flat list invoked the callback 49,176 times per workload. With interval checks, the counts were 1,162 for wrapping, 938 for pricing and 1,459 for lighting. Complete answers matched. On invoices, requiring exact values for threshold tests raised the count to 49,174 on the same tree. The interval version tested 335 slots, applied 196 cached writes and visited 3,236 nodes to collect 1,536 output pairs.

These counts describe workloads with local edits and mostly stable comparisons. Many state slots, fragmented leaves and dense output can make validation, storage and collection expensive. When each record subtracts the previous state from its own value, a changed input propagates indefinitely. Both methods ran all 49,152 callbacks across 24 follow-up queries.

## Applying the idea to fixed data

In `trial.py`, each scan observes a single integer parameter only through comparisons. Three programs find line ends as a column resizes, admit jobs that still meet deadlines as the initial delay changes, and retain route points far enough from the last retained point. Each scan records a range of settings that preserves every comparison. A fourth workload sweeps widely separated delays to challenge reuse. When decisions change frequently, the program can fall back to memoizing exact settings.
