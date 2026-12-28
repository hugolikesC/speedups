# Reusing ordered results by tracing which tasks read each input

An indexer records the positions of words in each document. It first looks for a draft. If none exists, it reads the published text. Adding a draft changes which text to index. Edits to the published version can then be ignored until the draft disappears. Even the lookup that found no draft is a dependency.

## Recording dependencies

The engine in `experiment.py` applies a function to an ordered tuple of tasks. Each call receives one task and a lookup function. The first job runs every task and records each key it reads, even on a miss. The caller supplies no edit log.

Groups of up to eight consecutive tasks share a dictionary. Each entry holds a value and a reader mask with one bit per task. When two tasks in a group consult the same supplier price list, the second reuses the value and sets its own bit. On the next job, the engine checks each recorded key once per group. It combines the masks for changed values with bitwise OR to identify tasks to rerun.

Before rebuilding an affected group, the engine clears the marked bits from every mask and drops entries with no readers. This retires the indexer's dependency on published text when a draft takes over. Each rerun records the new reads. The engine copies unchanged results by reference into a fresh tuple, preserving order and duplicates. If no task needs work, the engine returns the previous tuple intact.

## When reuse is exact

Run jobs sequentially against a mapping that stays fixed during each job. Tasks, lookup values and results must be deeply immutable. Callers must observe results by value. Keys must be immutable with stable hashing and equality. A missing key and a stored null value must mean the same thing. The function must be deterministic, always return a result and have no observable side effects. All varying inputs must arrive through the task or lookup. The function cannot inspect or retain the lookup.

The engine retains objects and compares their identities. A new task tuple or callable triggers a full rebuild. Replace the callable when its meaning changes. Mutating a retained object can leave a stale result. A fresh equal value can trigger extra work.

For an unmarked task, the first lookup still returns the same value. Given an identical sequence of reads so far, the function must choose the same next key or finish with the same result. The argument covers conditional reads.

## Work and limits

The demonstration checked complete ordered answers for 12 jobs of 96 tasks per application, including the first job. Direct evaluation ran all 1,152 tasks in each case. Tracking required 103 calls for the document index, 104 for grayscale thumbnails and 198 for purchase cost tables. These counts depend on the edit sequence.

For the document index, direct evaluation visited 73,728 tokens and made 2,296 source lookups. Tracking visited 6,592 tokens and made 2,307 lookups, including 2,105 validation reads. Each traced read also costs a local dictionary lookup, a mask update and a write. A partial update still fills every output slot. Storage includes the previous results and one entry per distinct key in each group. Old and new entries can coexist during a rebuild.

Look for costly tasks with sparse edits. Cheap tasks may save too little work to justify tracing them.

If validation flags every task, the engine drops the cache and runs directly. It monitors up to three changed keys and resumes recording when any one stays stable. If those keys keep changing, the engine can miss reusable work indefinitely.

## Fixed dependencies

In `trial.py`, each output names three input slots. A reverse index maps each slot to its readers. The programs find common openings for rooms, staff and equipment, update catalogue prices after tax or discount edits, and rebuild localized page paths. An adverse case changes every page slug on each publication. For widespread changes, the engine can recompute the entire view.
