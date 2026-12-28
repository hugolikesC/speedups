# When to build a shared index for an immutable snapshot

A table view needs the height of a range of rows. It can add the heights directly or subtract two prefix sums. Building the prefix sums for 128 rows takes 128 reads and 129 writes, including the initial zero. A request for 32 rows saves 30 reads once the index exists. A request for one row still takes the direct path.

Several views may share the same table, even if each view opens only briefly. Put one counter on the immutable snapshot and start it at the construction cost, here 257. Each view contributes the reads its request could avoid. No reader needs to predict whether it will return.

## Making the decision

Count one unit per source record read, index slot write or indexed lookup. Charge only the excess cost of direct work over indexed work. If it reaches the remaining budget, build before serving the request. Otherwise, deduct the charge and serve it directly. A large first request can qualify on its own. After construction choose the cheaper path for each request.

A translation search can stop at any record. An indexed lookup takes one read, so a scan that finishes after six records spends five units of budget. Stop probing when the number of reads reaches the remaining budget. If the search is still unfinished, the next probe would justify construction. Build and look up the current token, counting every abandoned probe. Filling the table in reverse record order preserves the first match for each code.

## What the rule guarantees

Assume sequential calls, fixed costs and one permanent index that gives exactly the same answers as direct evaluation. Let B be its construction cost, M the sum of the cheaper service costs and R the total extra cost of serving every request directly. The better of staying direct and building immediately costs M plus the smaller of B and R.

If R is below B, the rule stays direct. Otherwise it pays M plus B plus the excess already spent. That excess is at most B because even an interrupted search stops at the remaining budget. The total is therefore at most twice the cost of the better choice in hindsight for every prefix of the request stream. This bound excludes partial indexes, eviction and concurrent updates.

## What the demonstration counted

In each of three examples in `experiment.py`, 24 clients took turns making five calls each. The checks compared complete ordered replies, including repeats.

For 120 height queries, direct summation took 2,496 accesses. The shared plan took 725, comprising 384 direct reads, 257 construction accesses and 84 indexed reads. Building immediately took 473. For 4,056 pixels passing through four 256-entry lookup tables, composing the tables on demand took 6,560 accesses against 16,224 direct. For 240 tokens, a shared translation table took 464 accesses against 2,920 direct and 4,193 with separate budgets per client.

Stopping just after construction can be costly. On the same 128 rows, four queries spanning 128, 128, 6 and 3 rows took 521 accesses against 265 direct. Replacing the snapshot resets the counter and can repeat this loss.

The plan holds the input and index references and one counter. Each interval or pixel run needs a cost test. Every token checks for an index. Releasing the plan can drop a reference per slot. The access counts exclude bookkeeping, arithmetic, allocation, release costs and common input and output traffic.

## Sharing intermediate results

The programs in `trial.py` explore sharing parts of a calculation. They compose transforms for visible parts of a drawing, reconstruct directory drafts from edits and compute completion times along job prerequisites. Each nonroot node has one parent. A sparse query walks back to a known value, then fills missing values in forward order. Different targets can share ancestors. Dense requests use a forward pass up to the highest target ID. In the adverse case, each production line has an independent chain ending in a requested job.
