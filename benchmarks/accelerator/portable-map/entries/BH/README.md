# First-batch mapping with bounded reuse

A batch might begin with individual picture labels and end with the same
few byte strings on thousands of prints. This implementation revisits
the decision to reuse results in each block of 1,024 positions.

## Eligibility and order

Batches shorter than 64 positions go directly through map. For longer
batches, reuse requires every item to have the same exact type, either
bytes, str or int. The check compares type objects by identity, so even a
class with custom equality cannot interfere. A mismatch anywhere sends
the entire tuple through the callback in input order. No input values
have been compared or hashed at that point.

A uniform batch needs one result. Adjacent equal blocks can share a
reply. Otherwise the mapper tries an existing dictionary when both ends
are present. A missing interior key abandons that lookup before any
callback runs. On a fresh decision, three short windows test for
repetition. If they suggest reuse, an insertion-ordered dictionary
collects the block's actual distinct keys. When at least a quarter of
positions repeat, unseen keys are evaluated in first-occurrence order
and the results are looked up in the original order. Sparse repetition
falls back to direct mapping. Uniform blocks also have a count check.

The callback must be pure and deterministic with immutable outputs.
Dictionary membership distinguishes missing keys from false or empty
results. Direct mapping checks its output length because a callback
raising StopIteration can silently end a map. That case raises
RuntimeError, as does StopIteration escaping a block generator or a
single evaluation. Other callback failures propagate.

## Costs and limits

The per-call dictionary holds at most 2,048 keys and clears before a
block could exceed the limit. The current and previous blocks together
add at most 2,048 distinct keys. The final tuple consumes block replies
in order. No earlier job contributes state.

An exact type pass and sampling can cost more than a trivial callback.
The windows can miss a repeating region or suggest one in an otherwise
unique block. Dictionary collisions, cache clears and a late miss in
a mostly cached block can also add work. A long run of equal labels or
a repeated set of expensive conversions offers more opportunity for
reuse.

Run `python3 -B -bb check.py` for deterministic checks of traffic
changes, collisions, mixed and hostile inputs, result types, exception
handling and independent calls.
