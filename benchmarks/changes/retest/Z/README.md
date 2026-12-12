# Reuse for a mix of recurring and one-off requests

`candidate.run(evaluate, initial, frames)` takes the complete edit journal
described in [the protocol](../../PLAN.md). It applies each edit before
answering that frame and yields a fresh list in request order. A missing
field reads as `None`. An edit of `None` removes a field.

The first batch measures direct work. For a small batch with many duplicates,
one evaluation per distinct ID suffices. Two bounded sets remember sampled
IDs across batches. If the fraction seen before times the observed cost per
evaluation reaches 165 ns, the method starts recording dependencies for
returning IDs. New IDs still use ordinary dictionary reads. Cheap work, low
overlap and heavy eviction can send the method back to direct evaluation.
Timing affects the amount of work and can vary between runs.

## Why a hit is valid

Each tracked read subscribes the request to that field, including a missing
field. Before applying an edit, the method discards every cached answer
subscribed to a field whose type or value changes. This also happens on
frames without requests. A surviving answer has all the same read results.
By determinism, each successive read follows the same branch and the final
answer has the same type and value. Recomputing an invalid answer records the
new path even if its output happens to be identical. Old subscriptions can
cause extra recomputation.

## Limits and checks

Each history set holds at most 2,048 IDs. Recording resets after 32,768 read
events or 4,096 cached answers. A trace that exhausts the budget is never
cached. These limits count references and events. Object sizes, the live
state and the frame's output can still be large. Sampling can miss useful
repetition. Short streams, cheap queries and frequent edits to shared inputs
can cost more than direct evaluation.

Run `python3 -B check.py` with Python 3.10 or later. The standalone checks
exercise both timing paths, mixed requests, repeated and missing reads,
deletion, branch changes, cache limits and independent iterators. They check
reads and exact outputs against direct evaluation and retain the output lists
to catch later mutation.
