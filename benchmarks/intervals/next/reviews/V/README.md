# Auditing interval repairs after a partial result stabilizes

Run `python3 -B audit.py PATH/TO/interval.py PATH/TO/candidate.py` with
Python 3.10 or later. Supply only trusted modules. The script loads both
files, sends both engines the same operations and compares each reply with
an independent model. It exits with an error on a discrepancy.

## What the cases challenge

* **Print queue.** A proofing machine has five presets. It prints a page,
  prints a strip and advances, turns the preset dial or selects a preset.
  Its preview keeps the first three outputs with absolute positions, labels,
  preset numbers and a boolean strip marker. A seeded edit session mixes
  range previews, repetitions, duplicate writes and cache clears.
* **Silent blocks.** A changed preset can travel across many blocks that
  produce the identical empty preview. Once the preview fills, the preset
  can still change. Repeated strips test both effects through counts of
  2^63 − 1, including a rewrite of the repeated position. The oracle uses
  modular arithmetic for the final preset and emits at most three records
  at the original position.
* **Priority edits.** Equal priorities favor the earlier entry. Reusing
  the winning input object allows a prefix to stay identical while a later
  edit in the same group changes the overall winner. The script repeatedly
  edits the same cuts, changes their surrounding context before a long
  query, edits half the blocks and probes a clipped final block.

The range oracle reads the current plain records in order. It uses complete
rendering followed by truncation for previews and stable maximum selection
for priority. The inputs and contributions seen by the engines are immutable,
unhashable tokens that reject comparisons. Checks distinguish booleans from
integers, require mutators to return None and revisit saved answers after
the engines are released.

## Observations and limits

Both implementations matched the model for 427 queries, 144 repetitions,
41 replacement batches and four clears apiece. The audit rechecked 1,142
saved replies across the two engines. These finite examples cover selected
block sizes and transition rules. They cannot rule out all stale summaries.
An edit to a silent preset change can still require scanning a long suffix
when boundary states keep differing, even if the visible preview stays fixed.
