# Exact invalidation for wide conditional queries

This variant keeps the checked API, callback guards and cleanup from
[`native/masked/queries.c`](../../masked/queries.c). It records which
questions directly use each input or child answer. A changed input can
invalidate its users even when nobody requests an answer in that batch.

## Use

`make(initial, count, compute)` accepts a plain input tuple, a nonnegative
plain question count and a deterministic callable. `apply(edits, requests)`
validates a plain dict of replacements and a plain tuple of question IDs.
It commits all edits, then returns a tuple in request order with duplicates.
`clear()` drops the cache and preserves current inputs.

Use exact integers in [−10¹⁸, 10¹⁸], strings, bytes or `None` for inputs
and answers. Booleans and subclasses are excluded. Each `compute(q, read,
ask)` may read valid input indices and ask smaller questions. Use plain
integer indices. The depth limit of 24 includes cached subtrees. Keep the
callbacks local, propagate their errors and use one caller at a time.
An invalid batch leaves state intact. A computation failure preserves
committed edits and discards all cached work.

## Why an answer stays valid

During a miss the engine records each distinct direct source once. Each
active depth has its own temporary bit on the source, so a nested child
can read the same input without losing the parent's mark. The engine
links these edges into reverse lists only after the answer passes validation.
A child with no input dependencies is constant and only contributes height.

When a value or its exact type changes, the engine walks its reverse lists.
It removes every affected answer from all its sources before visiting that
answer's users. Multiple paths to the same answer thus invalidate it once.
Logical height increases along the walk and bounds recursion. Surviving
answers saw no change on their previous paths, so determinism preserves
their reads, branches and output. Recomputed questions install new edges
even if their output stayed equal.

A top-level hit takes one answer-pointer check after index validation.
Read-only batches collect the initial run of hits during validation.
There are no folded input IDs, histories or per-hit dependency scans.

## Costs and limits

On a tested 64-bit build, the input vector takes 8 bytes per input. First
demand allocates 104 bytes per possible question, including two inline
edges. The first input read adds 16 bytes per possible input. Larger edge
arrays double on growth, use 24 bytes per slot and are freed on invalidation.
Storage also includes scalar contents and temporary space linear in the
request count. A widely shared edit can visit many cached users even on
an empty request. Reverted edits and unchanged derived results can still
cause misses. Large dependency sets can cost more memory than fixed masks.

## Build and check

Use a C11 compiler and matching development headers for GIL-enabled CPython
3.10+ on macOS or Linux. From this directory, build in a temporary folder
using the existing helper.

```sh
work=$(mktemp -d)
cp queries.c ../../masked/build.py "$work/"
lib=$(python3 -I -B -S "$work/build.py" "$work/ext")
python3 -I -B -S -bb -X dev check.py "$lib"
python3 -I -B -S -bb -X dev ../../masked/check.py --module "$lib"
python3 -I -B -S -bb -X dev ../../audit/check.py --module "$lib"
```

The local check covers changing routes over 4,097 data inputs, shared reads,
large fan-in, empty demand, constant chains, failed computations and release.
