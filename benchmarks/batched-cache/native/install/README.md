# Try the native batch cache locally

Build an optional `speedups_chain` or `speedups_trim` package in a directory
you choose. The default method is `chain`.
Use a GIL-enabled CPython 3.10+ with development headers and a C11 compiler
on macOS or Linux. On macOS the command line tools and SDK must already be
available. This uses local files and the interpreter's compiler settings,
including any `CC` override. It downloads nothing and leaves the installed
`speedups` package and Python environment alone.

## Quick start

From the repository root in a POSIX shell, run these commands with the
same interpreter throughout.

```sh
tools="$PWD/benchmarks/batched-cache/native/install"
trial="$(mktemp -d)"
python3 -I -B "$tools/local.py" "$trial/runtime"
PYTHONPATH="$trial/runtime" python3 -B "$tools/example.py"
```

The [example](example.py) prints one list per batch.

```text
['Order sent', 'Order paid', 'Order sent']
[]
['Order sent', 'Order paid']
```

## Opt in to trim

Use the same shell variables and a second fresh output path. To try trim
alone, set `tools` and `trial` as above and skip the default build.

```sh
python3 -I -B "$tools/local.py" --method trim "$trial/runtime-trim"
PYTHONPATH="$trial/runtime-trim" python3 -B "$tools/example.py" --method trim
```

The output lists are the same. [Trim](../trim/README.md) usually removes
the oldest entries by repairing local clusters. [Chain](../chain/README.md)
rebuilds the table on overflow. Each uses its own extension and implements
the same batch contract.

## Use your own code

Use the same command-scoped `PYTHONPATH` and import
`from speedups_chain import run` or `from speedups_trim import run`.
You can put both directories on `PYTHONPATH`, separated by a colon,
to use both packages in one process. The output path printed by the builder is
the directory to put on the import path. Python's isolated mode ignores
`PYTHONPATH`, so use `-I` only for building or testing. You can run the
scripts from any directory using their absolute paths.

`run(evaluate, batches, max_entries)` yields fresh lists in request order.
Supply plain lists of plain strings, a deterministic function with shareable
answers and a positive integer capacity. In the example, the first list
evaluates each status once. Only the last distinct status survives at
capacity one, so the last list reuses `order_sent` and computes `order_paid`
again. The cache can grow beyond the limit during a batch. See the notes
for [chain](../chain/README.md) and [trim](../trim/README.md) for memory
use and restrictions.

## What the builder checks

Choose a new directory under an existing parent. The builder refuses
existing paths, including empty directories and symlinks. It checks the
SHA-256 digests of the selected helper, C source and driver in
[chain](../chain/) or [trim](../trim/), then calls that helper in temporary
staging. Each method has independent pins and needs only its own sources.
The driver's sole edit makes the extension import package-relative. An
isolated Python process checks results and evaluator calls before the
package directory moves into place. Only the selected package's
`__init__.py` and interpreter-specific extension are needed at runtime.

Use a fresh output path for a new interpreter or ABI. If a build fails,
check for a matching checkout, compiler and headers. Ordinary failures
clean up the staging files and remove the new output directory if empty.
When finished, discard your trial directory. There is no uninstall step.

## Verify locally

```sh
python3 -I -B "$tools/check.py"
```

The checks use temporary directories. They exercise package imports from
an unrelated working directory with conflicting module names, both example
commands, existing paths, mismatched sources, an unavailable compiler and
an invalid build artifact. A separate check builds each method in isolation
and imports both in one process. The checks passed on macOS arm64 with
CPython 3.10.22, 3.13.18 and 3.15.3. Linux remains untested here.
