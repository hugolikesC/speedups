# Reusing prefix scans after edits with deferred validation

A receipt preview shows four items. An export needs running totals for all 24. Correcting item 21 leaves the preview unchanged. The export can reuse the total after item 20 once it verifies the first 20 items.

This is a prefix scan. Each step reads a row and the previous state, then produces one output and a new state. The same pattern governs page layout, where paragraph heights determine vertical positions, and job dispatch, where assignments change worker availability.

## What the cache knows

On the first request, initialize the state from the settings and scan just the requested rows. Keep each output and a checkpoint containing the row and its outgoing state. Pack the outputs into an immutable tuple. `experiment.py` caches replies for four lengths, evicting the oldest when a fifth arrives.

Track how many retained rows have been verified against the active input. The cache recognizes the same immutable snapshot by object identity. A different snapshot requires a settings comparison. Changed settings force a restart. With equal settings, reset the verified length to zero and compare rows only as far as the request requires.

A short read can leave a longer answer in memory. Before returning it, compare the unchecked rows with the inputs saved in their checkpoints. Several versions may have passed since the last full read. At the first mismatch, discard that checkpoint and everything after it, including replies covering the change. Resume from the preceding state. In the receipt example, a full export now needs four new steps.

The guarantee follows one row at a time. Equal settings give equal initial states. Equal rows with equal incoming states give equal outputs and outgoing states. This requires fixed, deterministic functions without side effects, sequential requests and deeply immutable data. Equality must imply interchangeability. Every relevant setting must be recorded. A calculation that divides each amount by the total of the requested rows violates the rule because a longer request can change earlier outputs.

## What the checks counted

The receipt, layout and dispatch tests each covered 12 versions of 24 rows. Only row 21 changed between versions. Six rounds of requests for 4, 8, 16 and 24 rows per version gave 288 requests per application, starting with an empty cache.

Recomputing each request took 3,744 row steps. A cache of complete replies by length took 624. A stronger control extended one output list as demand grew and cleared it on any version change. It needed 12 initializations and 288 steps. Checkpointing needed one initialization and 68 steps, with 24 initial steps and four for each of 11 corrections. All methods returned the same ordered results.

Both the growing list and the checkpoint cache made 231 row comparisons. The checkpoint cache saved 68 checkpoints, discarded 44 and served 273 requests from complete replies. It packed 316 output references into tuples, compared with 624 for the growing list. These counts describe this request sequence. The value of avoiding a step depends on the work inside it.

## Where reuse ends

A new reply length still requires packing every requested reference. Cycling through 24 lengths four times yielded no complete reply hits. A change at the first row can require full replay. The implementation bypasses inputs above 64 rows to bound retention. Large states can still be expensive, especially if each checkpoint contains a growing copy of the history.

A related approach in `trial.py` tracks separate edited positions. It recomputes each affected region until the outgoing state matches the stored one, then skips unchanged rows up to the next edit. The programs update stock balances after corrected sales, renumber lists in a document and decode sensor packets between absolute readings. The adverse case changes the first delta in a stream without resets, so every later reading depends on the correction.
