# Integer pipelines

A calculation that takes integer IDs, reads integer fields, transforms integer scores and optionally returns the best positions can use a tighter contract than the general [program](accelerator.md). All values stay as arbitrary precision Python integers. One factory works with portable Python or an explicitly loaded [CPython extension](fastprogram.md).

To specialize an existing two-stage plan, use `program.as_integers()`. For [JSON output](integer-output.md), attach `emit` to the resulting stream. Read `fields` between calls for a copy of the last committed field values.

~~~python
from speedups.accelerator import Accelerator

def boxes(item, read):
    size = read("large") if item >= 5 else read("small")
    return (item + size - 1) // size

engine = Accelerator(verify=True)
cost = engine.integers(boxes, lambda n: 12 * n, {"small": 2, "large": 5})
assert cost((2, 3, 5, 3, 8)) == (12, 24, 12, 24, 24)
assert cost((2, 3, 5, 3, 8), {"large": 2}) == (12, 24, 36, 24, 48)

leaders = engine.integers(abs, lambda n: n // 10, k=2)
assert leaders((-47, 44, 90, 43)) == (2, 0)
~~~

## Contract

Call `engine.integers(score, post, initial=None, k=None)`. With no fields, use `score(item)`. With a dictionary, even an empty one, use `score(item, read)`. A field name is a nonempty plain string. A reader is valid only during that invocation. A missing name raises `KeyError`. Do not catch a failed field lookup and return a value. Use an explicit field for a conditional default. The initial dictionary is copied and its set of keys is fixed.

Send a plain tuple and an optional plain dictionary of absolute changes to `op.apply(items, changes)`, also spelled `op(items, changes)`. Changes apply before the first calculation. A plain map takes no changes. Each item, field value and result at each stage must be a plain integer. Booleans and subclasses are rejected. No width restriction is imposed on these values. An optional positive k up to the number of items returns winning **positions**, sorted by decreasing score with ties going to smaller positions. Without k the output is the full transformed tuple. Pure functions, stable inputs, one caller at a time and value semantics are required.

The `backend` property identifies the active implementation. `stats` gives inputs, score evaluations, post calls and route for the last successful frame. `clear()` drops reusable values and counters while preserving current fields. `reset()` restores initial fields as well. Failures roll back changes, and the program may drop cached work. Verification runs a fresh calculation independently and checks the complete output, excluding that extra work from the counters.

## Routes

With positive capacity, `strategy="reuse"` permits both source and post-result reuse. `strategy="direct"` or capacity zero forces fresh evaluation at both stages. `auto` can temporarily bypass caching when the previous frame had many misses and the current sample shows little repetition. It tries caching again within four frames. The native sample checks up to 16 positions, their distinctness and any still-valid entries. The portable implementation uses a similar probe against its own indexes. Probes only affect the amount of work. Sampling never accepts an answer on behalf of an unchecked item.

In portable plain mode a bounded LRU remembers the complete transformation. Watched mode maintains reverse subscriptions, clearing a generation when its admission budget runs out. Old subscriptions can cause extra work after a branch switches. Native mode records the fields actually observed at each key and checks their current values on use. Both implementations can share a post result across different items. Each table retains at most capacity keys, plus an optional previous layout bounded by capacity positions. The size of each key, observed read set and temporary batch also affects memory.

## Explicit native build

~~~python
from tempfile import TemporaryDirectory
from speedups.accelerator import Accelerator
from speedups.fastprogram import build

with TemporaryDirectory() as directory:
    engine = Accelerator.from_native(program_path=build(directory), verify=True)
    op = engine.integers(abs, lambda value: value * value)
    assert op.backend == "native"
    assert op((-5, 2, 5)) == (25, 4, 25)
~~~

The alternative `paths = Accelerator.build_all("my-build")` compiles the edit detector, ranking, integer program, nested query engine, both JSON writers and the [ordered reduction engine](accelerated-edits.md). Use `Accelerator.from_native(*paths)` to bind all six. For another process with the same interpreter and platform, pass the individual trusted paths by name using `diff_path`, `top_path`, `program_path`, `query_path`, `row_path` and `object_path`. Each omitted component keeps the portable implementation. The original two-file `Accelerator.build(directory)` still returns the change detector and ranking engine only.

Compiling requires a C11 compiler and development headers for a regular GIL-enabled CPython build on macOS or Linux. Use a new or empty directory. Loading a library executes native code. Use only trusted binaries built for this interpreter. The portable wheel contains source and does not build or download binaries automatically. Include compilation and loading in a short job's cost if they are paid on every run.
