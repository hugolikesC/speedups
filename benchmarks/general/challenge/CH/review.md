# Readiness during whole-slot edits

A single failing slot is enough to keep the answer false. This transfers
to documents, signal buffers and rosters when validation is pure, each
replacement is complete, and the caller needs just one readiness bit.

The competitor separates ready and blocked runs. It reserves false answers
and writes only the true positions. A dense array holds the latest unchecked
value per slot. A FIFO queue holds its index once, preserving first-touch
order through repeated updates. Repairing the blocker drains the queue
until another failure appears. This avoids hashing slot indices and gives
a different order of discovery from the submitted dictionary. Neither
order can predict which blocker will survive longer.

For initially short pages (at most 32 characters each), an eager list of
validity flags and a failure count avoids queue maintenance. This heuristic
can miss later opportunities if pages grow. Both paths use linear state in
the slot count plus the output and temporary validation storage.

**The main risk is a lack of superseded versions.** When each slot changes
once before a repair, deferral can leave every check necessary and move a
full collection's work onto a single repair. The eager baseline bounds
the work of each edit to one check. Cross-slot rules and complete lists
of errors also need different state.

Both seeds illustrate this limit. All three incremental methods performed
695 validations on the repair case. For rosters, the FIFO competitor used
389 and 392 validations against 370 and 398 for the submitted method.

Run `python3 -B check.py path/to/trial.py` for ordered Boolean comparisons,
small exhaustive edit histories and counts of part validations. Those
counts exclude bookkeeping and the variable work inside each check.
