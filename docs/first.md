# Return the first answer without training

For a single batch of independent items, start with `map_once`. It takes a pure function and a plain tuple, then returns a plain tuple in the same order. It performs no trial calls, reads no saved profile and imports no planner or native backend. All its decisions and computation happen during this call.

~~~python
from speedups.first import map_once
from unicodedata import normalize

def clean(label):
    return " ".join(normalize("NFKC", label).casefold().split())

items = ("Blue  XL", "Cafe\u0301", "Blue  XL", "RED") * 1000
answer = map_once(clean, items)
assert answer == ("blue xl", "café", "blue xl", "red") * 1000
assert answer == tuple(map(clean, items))
~~~

## Use an installed native wheel

When the optional platform wheel matches your interpreter, replace `map_once` with `map_bundled` from the same module. The callback and output contracts are identical. Each call starts empty. The implementation handles exact homogeneous integers, strings and bytes in blocks of 1,024 items. It samples a block for duplicates or continues reuse from a block with at least a quarter of positions served by previous results. A bounded table holds up to 4,096 entries. Each lookup checks at most eight slots and verifies equality before sharing any value. An eviction or a missed repeat can cause extra evaluations. A run of distinct values followed by repeats gives a later block another chance to find them.

This option needs the packaged binary and never invokes a compiler. It raises `ImportError` if the extension cannot be loaded. The ordinary `map_once` stays portable even with that wheel installed. Both methods allocate space for the full output.

## When can it help?

The opportunity is an expensive calculation applied to equal values several times in one batch. The function must return interchangeable immutable answers for equal inputs of the same plain type. Reusing an answer can change object identity, skip a callback or change call counts. Avoid side effects such as reading changing settings, writing to a file or sending a request. Exceptions from the calculation propagate. A callback raising `StopIteration` raises `RuntimeError` so a partial output cannot pass as a complete answer.

The adapter calls the direct loop for fewer than 32 items. For longer inputs it inspects up to 512 items, without calling your function. If over three quarters of that prefix are distinct, it uses the direct loop. Only homogeneous tuples of exact integers, strings or bytes can reuse answers. A mixed tuple, a subclass, a float or a custom object keeps direct map semantics. This protects distinctions like `1` and `True` or positive and negative zero.

The reusable path checks all item types, evaluates distinct values and reconstructs the order. For batches over 4,096 items it works in blocks and carries a table of up to 4,096 answers between blocks. It may clear that table before a new block. No answer survives in the adapter after the call. Memory for the full output still grows with input length.

## Choosing a comparison

Compare with `tuple(map(clean, items))`, including the full call, import if relevant, and at least one case where inputs are all new. The sample may miss repetitions that occur late. The extra work can lose to a cheap function even if many values repeat. A direct call also avoids importing this module. The [stream planner](streams.md) remains available for learning a choice from earlier, separate jobs when there is sufficient demand to cover the training cost.
