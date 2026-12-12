# Try the native batch cache locally

Build an optional `speedups_chain` package in a directory you choose.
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

To try your own code, use the same command-scoped `PYTHONPATH` and import
`from speedups_chain import run`. The output path printed by the builder is
the directory to put on the import path. Python's isolated mode ignores
`PYTHONPATH`, so use `-I` only for building or testing. You can run the
scripts from any directory using their absolute paths.

`run(evaluate, batches, max_entries)` yields fresh lists in request order.
Supply plain lists of plain strings, a deterministic function with shareable
answers and a positive integer capacity. In the example, the first list
evaluates each status once. Only the last distinct status survives at
capacity one, so the last list reuses `order_sent` and computes `order_paid`
again. The cache can grow beyond the limit during a batch. See the
[implementation notes](../chain/README.md) for memory use and restrictions.

## What the builder checks

Choose a new directory under an existing parent. The builder refuses
existing paths, including empty directories and symlinks. It checks the
SHA-256 digests of [the helper](../chain/build.py), [C source](../chain/chain.c)
and [driver](../chain/chain.py), then calls that helper in temporary staging.
The driver's sole edit makes the extension import package-relative. An
isolated Python process checks results and evaluator calls before the
package directory moves into place. Only `speedups_chain/__init__.py` and
the interpreter-specific extension are needed at runtime.

Use a fresh output path for a new interpreter or ABI. If a build fails,
check for a matching checkout, compiler and headers. Ordinary failures
clean up the staging files and remove the new output directory if empty.
When finished, discard your trial directory. There is no uninstall step.

## Verify locally

```sh
python3 -I -B "$tools/check.py"
```

The checks use temporary directories. They exercise package imports from
an unrelated working directory with conflicting module names, the example,
existing paths, mismatched sources, an unavailable compiler and an invalid
build artifact. They passed on macOS arm64 with CPython 3.10.22, 3.13.18
and 3.15.3. Linux remains untested here.
