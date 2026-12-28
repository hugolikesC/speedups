# Reusing one row to answer a Boolean query after edits

Can any of 12 warehouses fill an order for 24 products? Suppose the third warehouse has enough of every product. A delivery to the first warehouse can change which site qualifies first. The answer to the original question is still yes. A sale at the third warehouse could change the answer.

A row whose result settles a question is called a witness. One true row settles an existential query. One false row settles a universal query. This works for finding a phrase in a document, detecting a bright patch in an image or checking that every catalog entry reaches the root within a fixed number of parent links.

## Learning which edits matter

A direct scan stops at the first witness. A stronger baseline saves its row number as a hint and tries that row first after the next batch of edits. If it fails, the scan skips that row and stops at the next witness, if any. Without a witness, the next nonempty batch requires a fresh scan.

The method in `experiment.py` learns dependencies on the retry that the hint baseline already performs. An indexing proxy records which cells the row test reads. If the row still decides the answer, the query keeps the set of indices. For the warehouse, these indices identify the products in the order. The earlier unsuccessful rows need no tracking.

The query applies every write in order and returns one Boolean per batch. The first write to a watched index discards the set, even if the value stays the same. If the set survives, no row test runs. Otherwise the old row remains a hint. Empty batches reuse the last answer after the first evaluation.

Why does this cover indirect reads? A catalog lookup reads a parent number and uses it to select the next cell. If every recorded value survives, the first lookup gives the same parent. Each subsequent lookup therefore follows the same path. Changing a link on that path invalidates the set before the query can reuse it.

## Costs and evidence

Setup copies the array of immutable integers once. A hit takes expected constant work per write with a hash set. The prototype accepts traces of 4 to 64 reads and retains at most 64 indices. Longer tests still pay for the proxy on every read. Batches over eight writes discard the set and bypass tracing. A rejected trace or a set discarded before its first hit pauses recording for eight retries.

In the synthetic order example, all three methods returned the same 192 answers. Direct scanning made 261 row tests and 4,631 stock reads. Trying the saved row first took 215 tests and 4,585 reads. With read tracking, the query made 60 tests and 865 reads. Each hit saves exactly one test compared with the hint. There were 155 hits in 192 batches. Maintenance included 171 membership probes and 18 traces covering 386 of the 865 reads. Savings must cover those operations, set allocation, and cleanup.

With two alternating winners over 192 batches, direct scanning made 288 tests and both other methods made 383. The stale hint often added a failed test. If every edit touches a watched cell, recording can cost work without saving a single test.

## Conditions and further tests

Keep the row count fixed and use pure deterministic tests that always return a Boolean. All changing inputs must be read through the indexed view with canonical nonnegative integer indices. All writes must pass through the query. Concurrent mutation, hidden state, and observable evaluation order break the argument. Comparing complete snapshots to discover edits adds a full array scan per batch.

The programs in `trial.py` ask whether an edited automaton accepts any sample word, whether any sequential plan meets all deadlines and whether any polygon covers a fixed point. A tiny automaton with frequent changes to the same transitions challenges the recording overhead. This version can also record all reads of a repeated unsuccessful search to justify a negative answer. That set can grow to the size of the input.
