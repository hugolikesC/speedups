# Index the work that repeats

`candidate.make` implements the trusted-input interval interface. It accepts
the reference class as its first argument and runs independently. It needs
pure deterministic scans, immutable data and contributions, finite integer
states, an associative ordered join and a two-sided identity. Scans must
compose across any cut with the correct incoming state and absolute offset.

## Admission and retirement

**Moving endpoints.** A stateless range spanning at least two block widths
has an interior boundary given by the highest differing bit of its first
and last included positions. The first miss at a boundary scans directly.
Later misses at that boundary build two ordered lists of distances and
summaries, one on each side. Binary search finds the longest contained
piece on each side. Extend it by scanning only the missing gap. Prepend a
left extension and append a right extension. A large inward miss also saves
a halfway point. As long as the boundary and latest checkpoints survive,
expanding a range scans only the newly covered positions.

Each side thins its checkpoints beyond 512 entries. The boundary index
retires after a budget of 8192 boundaries and inserted checkpoints.
A separate dictionary keeps up to 1024 exact range replies for any state.
A changed item retires both indexes. One-shot queries can pay for bookkeeping
without reuse. Shrinking ranges can repeatedly scan the same gap.

**Repeated window after edits.** Keep the last nonempty request separate.
Record touched blocks relative to its left endpoint. On replay split only
where needed, isolating a single touched block in at most two initial cuts.
Deeper cuts bisect the block span. An untouched sibling can remain one
large scan. Reuse it only with its original incoming state. Evaluate the
left side before selecting the right input. At three quarters dirty, drop
that subtree and scan directly. Switching windows drops the repair plan.

With B blocks this plan takes O(B) nodes. A recurring isolated edit with
stable neighboring inputs needs just one block scan and at most two joins
after initial isolation. Scattered edits can open previously cold spans,
and state changes can force downstream rescans. Replacements preserve
order, skip identical objects and copy the backing tuple on first use.

**Repeated position.** Cache a step by position and incoming state.
Extend a requested path until its end or a repeated state. Factor a cycle
at that state and store each predecessor's ordered contribution up to the
cycle entry. Other starts can use the same entry, whole-cycle powers,
products and final partial cycle. Different rotations of a cycle need
different paths to the shared entry. No contribution is reordered or
subtracted.

For S states and count C a cold walk takes O(min(S,C) + log(C+1)) work
in callback units. Each step uses its original offset. Editing a position
drops its paths. The index retires at the next repetition after a budget
of max(8192, 8S) step, prefix, power and result insertions. Other path
metadata is linear in this budget plus O(S + 63) during one call.
Short unrelated paths can waste setup. Contribution storage, list shifts,
slicing and cache release also cost work. `clear()` discards all summaries.

## Checks

Run `python3 -B check.py path/to/interval.py` on Python 3.10 or later.
The check compares ordered affine compositions with opaque values,
offsets, clipped windows, duplicate edits, retained replies and huge counts.
The diagnostic columns below give scan calls, positions scanned and joins
in that order. The cycle count is 2⁶³−1 per start. These counts exclude
internal bookkeeping.

| Request sequence | Reference | Candidate |
| --- | --- | --- |
| Extend a prefix 128 times | 160 / 1088 / 541 | 129 / 641 / 253 |
| Shrink a prefix 513 times | 576 / 3832 / 2616 | 514 / 8417 / 1002 |
| Edit one position 32 times | 160 / 2296 / 344 | 35 / 2296 / 64 |
| Edit 32 scattered positions | 160 / 2296 / 344 | 107 / 4568 / 254 |
| Repeat from all 19 states of one cycle | 19 / 19 / 2356 | 19 / 19 / 187 |
