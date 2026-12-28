# Calculate and encode one response

A display expects a JSON object containing the positions of two products. A stock update and the response must agree. Appending `emit` to a program encodes its complete result before committing field changes.

The same terminal works on [specialized integer programs](integer-output.md), including a native calculation paired with a portable writer or a portable calculation paired with a native writer.

~~~python
from speedups.accelerator import Accelerator

engine = Accelerator(verify=True)
counts = engine.watch(lambda item, read: read(item), {"oak": 8, "elm": 19})
display = counts.top(2).emit(("first", "second"), style="object")
items = ("oak", "elm", "oak")
assert display(items) == b'{"first":1,"second":0}'
assert display(items, {"oak": 23}) == b'{"first":0,"second":2}'
~~~

Provide a plain tuple of distinct plain string labels. Its length must match the result width on every frame. With `top(k)` that means k labels for ranked position IDs. Without it there must be one label per item. The call returns a new independent stream seeded with its parent's current fields. Encoding is terminal. You can still call `clear()`, `reset()` and `apply`, and inspect `fields` and `stats`.

* Default `style="rows"` produces a compact ASCII array of name and value pairs sorted by label, with a trailing newline. Use strings, None and integers of absolute value at most 10¹⁸. See [fixed rows](fixed.md).
* `style="object"` produces a compact UTF-8 object in label order with no trailing newline. It supports plain strings without surrogate code points, signed 64-bit integers, booleans and None. See [flat objects](fastobjects.md).

The calculation can replay an unchanged reply. The writer can then return the exact same bytes. The row writer can also reuse unchanged fragments. The object writer encodes a full changed record. A writer keeps its fixed layout and the last reply separately from the calculation's key budget. Use `verify=True` to compare the result to a separate standard library encoding as well as checking the calculation itself.

~~~python
from speedups.accelerator import Accelerator

job = Accelerator().watch(lambda x, read: read(x), {"a": 1}).emit(("count",))
assert job(("a",)) == b'[["count",1]]\n'
try:
    job(("a",), {"a": 10**40})
except ValueError:
    pass
assert job.fields == {"a": 1}
assert job(("a",)) == b'[["count",1]]\n'
~~~

When the record has already been calculated, use `engine.rows(names).encode(values)` or `engine.objects().encode(record)` directly. A [versioned snapshot](snapshots.md) is available as `engine.snapshots()` when the caller has reliable record IDs. The [optional build](integers.md) also provides checked native writers. All three APIs are usable with the portable package.
