# Apply an integer calculation to one complete job

When you already have a sequence of integer batches, use `Accelerator.first_integers(score, post, payload, *, k=None)`. This method chooses no profile, runs no sample jobs and retains no state after the call. Use a [continuing integer program](integers.md) when later updates need access to earlier work.

The ordinary constructor works without any native extension. With a matching platform wheel, `Accelerator.from_bundled()` explicitly loads its integer engine without searching for a compiler or reading a profile. Missing binaries raise `ImportError`. The wheel also supports continuing integer programs. All its other accelerator backends remain portable. Local builds with `Accelerator.from_native(program_path=...)` are independent of this option.

~~~python
from speedups.accelerator import Accelerator

def stock(product, read):
    return read("oak" if product == 0 else "pine")

def boxes(units):
    return units // 3

starting = (("oak", 18), ("pine", 27))
orders = (0, 1, 0)
frames = (
    ((), orders),
    ((("oak", 30),), orders),
)
job = (starting, frames)
engine = Accelerator(verify=True)
assert engine.first_integers(stock, boxes, job, k=2) == ((1, 0), (0, 2))
assert engine.first_integers(stock, boxes, job) == ((6, 9, 6), (10, 9, 10))

# An empty field list describes a plain function of one item.
plain = ((), (((), (-2, -3, 2)),))
assert engine.first_integers(abs, lambda n: 2 * n, plain) == ((4, 6, 4),)
~~~

## Input and output

The payload is a plain tuple of initial assignments and frames. All nested containers are plain tuples too. Each initial assignment or replacement is a pair of a nonempty plain field name and a plain integer. A name occurs at most once per set of assignments. The fields are fixed by the initial assignments. Frames contain `(replacements, items)`. Absolute replacements take effect before scoring, even on empty batches.

Use `score(item)` with no fields and `score(item, read)` otherwise. Read current values with `read(name)` during that callback only. A failed read must propagate. Pass the score to `post`. Items, raw scores and final values must be plain integers. Negative and arbitrarily large integers are supported. Booleans and subclasses are rejected. Use pure deterministic functions that depend only on values and on the current fields they read. Never use object identity, hidden state or callback counts to determine an answer.

Omit k to get each position's transformed value in order. A positive k requests the k highest positions in each batch. Higher scores come first, with earlier positions winning ties. Every batch must have at least k items. The result is a tuple of replies. A failed call publishes no partial result. Verification executes additional direct work, so turn it off for timing after checking your inputs.

## Optional native support

With a trusted local [native integer build](fastprogram.md), load the binary using `Accelerator.from_native(program_path=path)`. The accelerator can execute the entire job through one C call. It allocates up to 2,048 slots for item and transformation results, checks exact keys on hits and remembers which fields a score read. A collision can evict an answer. Fields sharing a bit can trigger extra recomputation. An earlier frame is reused only if its item sequence is equal and no field it depended on has changed.

Direct mode, capacity below 2,048 or a binary built before this entry point use the standard per-frame integer engine. With no extension, the standard engine runs in Python. Neither installing the wheel nor importing the package compiles anything. A fresh native build and load cost time. Include them in a first-use comparison whenever you need them.

Use [a single map](first.md) for one pure transformation, or the [stream planner](streams.md) to compare implementations on separate training jobs. Those two interfaces use their own input shapes.
