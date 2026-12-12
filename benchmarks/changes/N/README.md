# Two editor views across 37 public revisions

An unchanged page can point to a changed file. An unchanged import can
lead to a different line. These two source workloads ask for every active
view after each revision, including revisions outside the Python package.

View | Requests | Changed on revisits | Of those, requested file unchanged
---|---:|---:|---:
`n-link-manifests` | 104 | 78 | 30
`n-import-jumps` | 280 | 13 | 4

At `95fc691a`, the labs index stayed identical but the shared search README
it linked to changed. At `0f7c739f`, the `IntervalIndex` declaration moved
from line 51 to line 56 while the example importing it stayed identical.

## Views and inputs

* **Link manifests** scan `README.md`, `labs/README.md` and
  `reports/README.md`. For each relative inline link, resolve the path
  inside the repository and look up its Git blob or directory tree ID.
  Return sorted, distinct path and ID pairs, using `-` for missing targets.
  The scanner accepts simple ASCII path characters and strips fragments.
  It does not interpret Markdown escapes, code fences or reference links.
* **Import jumps** scan `speedups/__init__.py`, `examples/utilization.py`,
  `examples/window_stats.py` and the seven `tests/test_NAME.py` files.
  The names are `adaptive`, `flight`, `intervals`, `queries`, `race`, `ranges`
  and `numpy_ranges`. The first six also supply `speedups/NAME.py`.
  For each local import, return the symbol, module path and one-based
  declaration line in import order. A missing path gives `-` and a missing
  definition gives line zero. These files use simple single-line imports,
  at most one re-export and top-level class or function declarations.

Both outputs use tabs between fields and newlines between rows. The views
only read supplied strings. Neither view imports or executes the pinned files.

## Replay

Run from this directory using Python 3.10+ and a local Git checkout.

```sh
python3 -B check.py
python3 -B check.py --repo ../../..
python3 -B check.py --synthetic
```

The last command needs no Git history and covers removal, restoration,
missing links and redirected imports. The full check also verifies the
journal digest, independently resolves all 3,310 target rows and checks
653 symbol locations using Python's syntax tree.

`cases(seed, repo=None)` ignores the seed. The following command identifies
the exact commits in replay order, from the repository root.

```sh
git --no-replace-objects rev-list --first-parent --reverse 7dcd5d357cf0e5ba598617a386a899664e44ed0a
```

Both journals start empty. Each commit supplies changed Git object IDs
for all tracked entries, including directories, and UTF-8 text for only
the 19 files above. The loader reads pinned objects locally, ignoring
working files and later commits. It builds the deltas and sorted request
lists before timing. All link discovery, import resolution and output
formatting happen during evaluation. The public history contains additions
and replacements but no deletions or missing targets.
