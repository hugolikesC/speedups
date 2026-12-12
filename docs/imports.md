# Load the requested tools on first use

A short program that only uses `Graph` previously imported every public
tool. That also loaded `asyncio` through the single-flight cache and
`inspect` and `dataclasses` through the race scheduler. This change moves
that work to the first request for each tool. It changes only the package
initializer.

`import speedups` sets up the public names and their defining modules.
An absent public attribute goes through the module's `__getattr__`,
which uses the regular Python importer and caches the original object.
Exceptions from that import propagate to the caller. A failed request
can be retried. Class identity, exception matching and function pickling
use the same objects as a direct submodule import.

The order of `__all__` and the names in `dir(speedups)` are preserved.
For example, `speedups.graph` still resolves to the implementation module.
Listing names does no extra loading. Accessing every name, including
through `from speedups import *`, still loads all the exports. Additional
modules such as `speedups.fastrows` retain normal explicit import behavior.

## The name race

The package has both a submodule named `race` and a function of that name.
Existing callers get the function from both `from speedups import race`
and `import speedups.race as alias`. To request the actual module, use
`importlib.import_module("speedups.race")`.

Python normally binds a newly imported child module on its parent.
If that happened first, the module would hide the function and a lookup
hook for missing attributes could never run. Until that one publication,
the package uses a temporary subclass of the standard module type.
It binds the function as the child finishes importing and restores the
ordinary module type. An explicit override already present is preserved.

## Observable differences

- `vars(speedups)` only includes resolved exports. Use `dir` or `__all__`
  to discover the full surface. Code that relies on the exact module type
  can see the temporary subclass. It remains an instance of `ModuleType`.
- The first access bears its implementation's import cost. Errors in a
  particular implementation are now encountered when requested. Inspector
  tools that fetch every attribute will still trigger those imports.
- Tools that read only static source declarations may need the direct
  submodule imports. There are no runtime dependencies beyond Python.

## Verification

Run the checks from the checkout root on Python 3.10+.

```sh
python3 -B -m unittest discover -s tests -p test_exports.py
```

The tests start isolated interpreters for discovery, individual imports,
star imports, import order, identity checks, concurrent access, exceptions,
retry after failure, ZIP imports and `python -m speedups.fastrows --help`.
They check loaded modules directly and impose no elapsed-time threshold.

## What changed for an actual export?

A [dashboard export](../benchmarks/pipeline/accelerated/startup/PACKAGE.md)
starts a new interpreter, reads four prepared projects and writes every
line to a regular file. On CPython 3.13 with no package bytecode, a single pass
took 45.37 ms with deferred imports against 90.40 ms with the old
initializer. On 3.15 the medians were 45.64 and 89.15 ms. Both use the
same checked Python writer. The new setup won all 12 paired rounds
for each pass count on each interpreter. The fastest direct control
still won by median on the short run in both versions.

The [driver](../benchmarks/pipeline/accelerated/startup/package.py) uses
the [original input and timing rules](../benchmarks/pipeline/accelerated/startup/PLAN.md)
with six methods and two blocks of six position-balanced orders. To
replay the tables from saved records, run
`python3 -B benchmarks/pipeline/accelerated/startup/package.py --report`.

## Which tools benefit?

In [832 fresh launches](../benchmarks/imports/RESULTS.md), a short graph
calculation went from 95.91 to 44.00 ms on CPython 3.13 and 93.34 to
45.57 ms on 3.15. Code that imports everything gained little. On 3.13
it took 108.49 ms with deferred imports against 103.91 ms before.
See the [design and source checks](../benchmarks/imports/PLAN.md) for the
separate plain-process control and the matched launch order.
