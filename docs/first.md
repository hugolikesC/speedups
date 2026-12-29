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

## Two transformations in one call

Use `speedups.first.map_stages(prepare, finish, items)` when distinct inputs often produce the same intermediate value. For example, labels with unique serial numbers can share the same catalog description.

~~~python
from speedups.first import map_stages

def family(label):
    return label.partition("/")[0]

def description(name):
    return name.replace("-", " ").title()

labels = ("ice-blue/01", "sky/02", "ice-blue/03")
assert map_stages(family, description, labels) == ("Ice Blue", "Sky", "Ice Blue")
~~~

`items` must be a plain tuple. Both functions must be pure, produce immutable values and give interchangeable results for equal inputs of the same type. The result is the ordered tuple of `finish(prepare(item))`. When both steps run for an item they finish before the next item starts. Either callback's `StopIteration` raises `RuntimeError`. Other errors propagate.

Only equal plain integers, strings or bytes of the same type can share work. A repeated input can reuse the whole computation. Distinct inputs can share just the final step. Each table retains at most 4,096 keys within this call. Eviction and whether to use the input table are implementation details.

An expensive final step with many repeated intermediate values is a good candidate. If both steps are cheap or the intermediate values are all distinct, the direct expression `tuple(map(finish, map(prepare, items)))` may be faster. The number of avoided calls alone cannot predict elapsed time.

For the compiled implementation use `map_stages_bundled` in place of `map_stages`. It samples intermediate values as it goes, paying for a larger lookup table only after both a repeat and a crowded bucket. It can miss reuse that the portable code finds. A missed repeat causes another calculation and leaves the answer unchanged. Both APIs accept keyword arguments and keep no entries between calls.

## Use an installed native wheel

When the optional platform wheel matches your interpreter, replace `map_once` with `map_bundled` from the same module. The callback and output contracts are identical. Each call starts empty. The implementation handles exact homogeneous integers, strings and bytes in blocks of 1,024 items. It samples a block for duplicates or continues reuse from a block with at least a quarter of positions served by previous results. A bounded table holds up to 4,096 entries. Each lookup checks at most eight slots and verifies equality before sharing any value. An eviction or a missed repeat can cause extra evaluations. A run of distinct values followed by repeats gives a later block another chance to find them.

This option needs the packaged binary and never invokes a compiler. It raises `ImportError` if the extension cannot be loaded. The ordinary `map_once` stays portable even with that wheel installed. Both methods allocate space for the full output.

## When can it help?

The opportunity is an expensive calculation applied to equal values several times in one batch. The function must return interchangeable immutable answers for equal inputs of the same plain type. Reusing an answer can change object identity, skip a callback or change call counts. Avoid side effects such as reading changing settings, writing to a file or sending a request. Exceptions from the calculation propagate. A callback raising `StopIteration` raises `RuntimeError` so a partial output cannot pass as a complete answer.

The adapter calls the direct loop for fewer than 32 items. For longer inputs it inspects up to 512 items, without calling your function. If over three quarters of that prefix are distinct, it uses the direct loop. Only homogeneous tuples of exact integers, strings or bytes can reuse answers. A mixed tuple, a subclass, a float or a custom object keeps direct map semantics. This protects distinctions like `1` and `True` or positive and negative zero.

The reusable path checks all item types, evaluates distinct values and reconstructs the order. For batches over 4,096 items it works in blocks and carries a table of up to 4,096 answers between blocks. It may clear that table before a new block. No answer survives in the adapter after the call. Memory for the full output still grows with input length.

## Choosing a comparison

Compare with `tuple(map(clean, items))`, including the full call, import if relevant, and at least one case where inputs are all new. The sample may miss repetitions that occur late. The extra work can lose to a cheap function even if many values repeat. A direct call also avoids importing this module. The [stream planner](streams.md) remains available for learning a choice from earlier, separate jobs when there is sufficient demand to cover the training cost.

## Check the first two steps together

[Try an event export](../examples/stages/README.md) or use the generated examples to compare the first reply from each method with a direct pipeline and a dictionary. To check a source tree or installed package against independent reference values, use [the two-stage checker](check-stages.md).
