# Check a local wheel before release

From the checkout that produced the wheel, set `wheel` to its original
local filename, including the path. Use a trusted artifact. The check
executes Python from that wheel.

```sh
python3 -I -B -S tools/check_wheel.py "$wheel"
```

The [checker](../tools/check_wheel.py) uses Python 3.10+ and the standard
library. It works offline, installs nothing and removes its temporary
directory on exit. It expects this project's unsigned `py3-none-any` wheel
and the static project fields in `pyproject.toml`.

* Check the project name, version, Python requirement, pure-Python tag
  and filename against the checkout.
* Reject duplicate members and missing or extra RECORD rows. Check the
  SHA-256 and byte length of every file except RECORD itself, whose own
  digest and size must be empty.
* Compare the archive payload byte for byte with the package's Python
  files and bundled `pair.c`, `rows.c`, `queries.c`, `objects.c`, `top.c`, `diff.c`, `fused.c` and `editops.c` where present.
* Start a fresh isolated interpreter in temporary storage. Import every
  package module directly from the copied wheel and check its ZIP origin.
  Exercise examples including both graph interfaces, JSON writers, range
  queries, the composed accelerator, batch reuse and the built-in byte counter.

For an additional native smoke check on macOS or Linux, use a local C11
compiler named `cc`. The JSON and query extensions also need a supported
CPython interpreter and its development headers. On macOS install the command
line tools before running the check.

```sh
python3 -I -B -S tools/check_wheel.py --native "$wheel"
```

This checks the bundled byte counter on buffers, prefixes and a file.
It then builds and loads the seven CPython extensions together with
`Accelerator.build_all`. The checks include switching an active query
dependency, encoding JSON with both writers, detecting an edit, updating a
word ranking, processing ordered edits, and running an integer ranking
through the complete JSON writer. The portable checks also exercise
tuning, restoring saved choices, and a declared byte transformation.
The prebuilt loader is also checked on rows and queries. These tests
exercise the current machine only. Archive consistency alone cannot establish who
built a wheel or whether its code is safe to execute.
