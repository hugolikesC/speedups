# Choosing how to reuse a result after edits

`candidate.run(evaluate, initial, frames)` consumes one complete edit dictionary and one ordered list of request IDs per frame. It yields a fresh list and never reuses a saved output panel. Use Python 3.10 or newer and the standard library.

The evaluator must be deterministic and depend only on its request and positional `read(key)` calls. Keys and IDs are strings. Values are strings, bytes or integers. An edit to `None` deletes a key. Reads return `None` for absent keys.

## Three routes

* **Value validation** handles up to 12 requests. A saved answer is usable only when every observed value still matches in type and value. Edits that cancel between visits cost no reevaluation.
* **Reverse tracking** associates each read key with its readers. Real changes invalidate those answers. On mixed batches, new IDs can run directly until they recur. A disjoint request window runs directly.
* **Direct evaluation** takes over during broad rewrites or when multiple shared edits invalidate over half the index. In the latter case, surviving entries can still answer requests after each new edit is checked. Admission resumes after at most 32 bypass batches or earlier if edit volume falls or demand grows sharply.

If every previous read still agrees, determinism forces the same next read and ultimately the same answer. This covers missing keys, repeated reads and data-dependent branches. Abandoned branches may leave extra subscriptions until a rebuild. These can cause unnecessary work. No estimate decides whether a cached answer is valid.

The policy uses request overlap, edit volume and observed invalidations. Short streams, cheap functions or abrupt changes can favor a fixed strategy. Memory includes the current state, dependency records and stored answers. The caller supplies all edits.

Run `python3 -B check.py` for independent comparisons against full evaluation. Checks include an edit during an empty frame followed by a singleton and a larger redraw, typed answers, duplicate IDs, changing branches, deletion, dense churn, input ownership and output lifetime.
