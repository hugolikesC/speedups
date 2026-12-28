# Reuse that can start late in a batch

`run(function, items)` checks the whole tuple before comparing or hashing
any keys. Short batches go directly to the callback. For larger batches,
only exact strings, bytes or integers of one type qualify. All other
inputs run once per position in order, including mixtures of integers and
booleans. Results depend only on the current call.

## Spotting a change

Each window of up to 1,024 items gets its own decision. A small sample
spans the window and includes the final 16 positions. Repeated sample
values or familiar keys suggest a lookup table. A new cluster near the
end can therefore trigger reuse after a long stretch of unique work.

The sample never calls the function. Direct work stays pending until a
shortcut is found. If none appears, one ordinary map handles the whole
batch. Otherwise the earlier positions run first. Exact copies of the
preceding window reuse its answers, including a matching prefix for a
short last window. A constant window can repeat one answer.

A lookup pass stops on its first missing key. Only the unanswered suffix
needs attention. Grouping uses dictionary insertion order, so new keys
run in first-occurrence order. Full key equality resolves hash collisions.
An existing entry is valid even if its value is False or None. Each map
over callback inputs checks its result length because a callback raising
StopIteration can otherwise silently truncate the tuple.

## Costs and limits

The table retains at most 3,072 distinct keys, leaving room for up to
1,024 more in the active window. On overflow it keeps the current hits
and adds the misses. A later window may need to compute a dropped key
again. Input slices are bounded by one window. Output storage grows
linearly with the batch, including the temporary list on the reuse path.

A unique prefix followed by repeated groups offers an opportunity to
skip calls. Scattered repeats can evade the sample. Periodic values at
sample positions can also make an almost unique block look repetitive.
Type checks, hashing and extra copying may outweigh cheap callbacks.

Run `python3 -B -bb check.py` for order, type, collision, exception and
reuse checks, including classes that reject hashing and comparisons.
