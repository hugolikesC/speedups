# Independent checks for checked nested queries

Run from this directory using the interpreter that matches the extension.
The first command exercises the [checked Python API](../../../../docs/nested.md).
The second loads one explicitly supplied local extension with the module
name `_fastqueries` and calls `make(initial, count, compute)`.

```sh
python -I -B -S -bb check.py --reference
python -I -B -S -bb check.py --module /path/to/_fastqueries.so
```

Use the actual extension filename, including any interpreter tag. Run each
variant in a separate process. When staged outside the repository, pass
`--reference /path/to/speedups/nested.py`. Supply only trusted files. Loading
a module executes its code. The script builds nothing and uses only the
CPython 3.10+ standard library. It needs no study data.

## What the checks distinguish

- Each engine faces the same synthetic cases. For mixed edits, a separate
  table projection computes the expected answers directly from the latest
  input slots. Checks cover exact tuple and scalar types, answer order,
  duplicates, untouched edit mappings and answers held beyond engine
  destruction. Inputs include long strings, lone surrogates and large bytes,
  changes near the end of equal prefixes, overlapping mask bits, bursts of
  replacements and quiet stretches with no requests.
- A valid 24-question path can become invalid when a new parent asks for
  its cached result. The suite moves the split between fresh and cached
  computations across all 24 positions, with and without broad edits.
  It tries both child orders, an equal-answer shortcut and a return to the
  longer branch. A separate case uses question IDs above 2,000.
- Wrong container types, scalar subclasses, booleans, out-of-range indices
  and large integers exercise the checked boundaries. A bad batch must
  leave earlier inputs untouched. A failing computation must keep all
  edits and discard cached work, including when an earlier answer in the
  batch succeeded. The suite retries before and after fixing the input.
  Other probes cover reentry and an invalid child result ignored by its
  parent. Only the exception class matters.
- A weak reference tracks an acyclic callable across engine destruction.
  The probe needs no weak reference to the engine. With automatic cyclic
  collection suspended, it counts immediate releases, checks a saved
  reply, drops that reply and compares the payload reference count with
  its original value. These two counters are CPython diagnostics. A
  callable still live after explicit collection fails the check. A call
  counter also checks that `clear()` forces fresh computation.

The Python reference returned 591 successful batches, 5,627 scalar answers
and 194 expected exceptions on CPython 3.10, 3.13 and 3.15. All 32 callables
were released immediately and all 32 payload counts returned to baseline
on each interpreter. These finite checks cannot establish correctness for
every callback, detect every leak or measure speed.
