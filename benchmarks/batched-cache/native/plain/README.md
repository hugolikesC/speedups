# Move the ordered dictionary loop into a C helper

[The wrapper](flat.py) keeps one private dictionary for the stream.
[The helper](flat.c) moves a hit to the most recent position by removing
and reinserting it. It calls the evaluator on a miss and appends the
answer at the required output position. On overflow it copies just the
last K entries before handing back the list. The cost includes a scan of
the dictionary on overflow. In particular, overflow by a single key can
still be expensive when K is large.

Use the same [contract](../../../../docs/batched.md) as the Python
package. Input lists and string keys must have exactly those built-in
types. Keep them stable while the evaluator runs. The callback can
return any object safe to share. The wrapper converts an evaluator's
StopIteration into RuntimeError. Each call returns a new iterator with
its own state. The raw extension entry point is internal.

## Build in a temporary folder

From this folder on macOS or Linux with a C compiler and GIL-enabled
CPython 3.10 or later, including its development headers, run

~~~sh
out="$(mktemp -d)"
python3 -B build.py "$out"
PYTHONPATH="$out" python3 -B -X dev -bb check.py
~~~

The build helper uses this interpreter's extension suffix and linker
settings. GIL-disabled builds are outside this test. The regular package
does not build this extension. The test replays 5,040 lists with an
independent ordered reference, including reused input and output buffers,
callback errors, reentry and a shortened input list.

## Ownership

The loop takes a strong reference to the current key before calling Python.
An existing result also gets a strong reference before its old dictionary
entry is deleted. The result list stores only initialized positions and
the dictionary used for a trim stays intact during traversal. See the
CPython documentation on [list references](https://docs.python.org/3.10/c-api/list.html),
[dictionary iteration](https://docs.python.org/3.10/c-api/dict.html) and
[single-argument calls](https://docs.python.org/3.10/c-api/call.html).
