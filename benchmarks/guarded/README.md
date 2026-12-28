# Guarded literal search

A marker opens a match unless it immediately follows a fixed exclusion.
The new scanner checks the literal first so Python's regex engine can
search for that prefix. A direct expression, a hand-written `find` loop
and a guard-presence screen provide independent controls.

Try the package method from the repository root.

```python
from speedups.guarded import compile_guarded

pattern = compile_guarded("aa", "!", r"(?P<tail>b?)")
assert [(m.span(), m["tail"]) for m in pattern.finditer("!aaab aa")] == [
    ((2, 5), "b"), ((6, 8), "")
]
```

The first `aa` follows `!` and fails. The overlapping `aa` one character
later is valid. Filtering an ordinary unguarded `finditer` after matching
can lose that occurrence. Both manual controls preserve it.

## What is tested

The [frozen protocol](PLAN.md) compares cold compilation plus scanning
and scanning with a ready expression. Each pass retains every match.
It checks full ordered spans, captures, absent and empty groups, names
and last-group information outside the clocks. The contract excludes
pattern text and the internal search position. Sparse matches can favor
a literal search. Dense candidates or long, frequently successful
suffixes may leave little room for improvement.

The known Markdown example uses the [original path fixtures](../paths/README.md)
and the exact regex from that check. Here the output is all raw matches
before filtering or visiting link targets. The transfer panel uses
99 independent source slots, two newly derived seeds, ordinary and
adverse inputs, and str or bytes applications.

## Check or reproduce

Run in `benchmarks/guarded/` with Python 3.10+ for offline checks.
Only load trusted source files. The self-test needs neither enrolled
applications nor history. It uses independent position-by-position
suffix matches, overlap cases, bounded-fragment checks, temporary
generators, artificial ticks and negative controls.

```sh
python3 -I -B -S -bb check.py
python3 -I -B -S trial.py --verify py313.json py315.json
python3 -I -B -S tables.py
```

Verification checks the pinned files, record identities, dimensions,
orders and duration fields. It does not import applications or access
Git history. It cannot authenticate the original clocks. The reporter
also checks for consistent jobs across releases. See each job's row
for the marker starts, blocked candidates and faster controls.

Full replay needs the three local Git commits named in the path
protocol. The fixture uses local read-only `ls-tree` and `archive`
commands with network protocols and lazy fetching disabled. It checks
the Markdown bytes against their Git identities and never executes a
historical program. Use `--repo DIR` for a separate trusted local clone
if your checkout lacks the objects.

```sh
python3 -I -B -S trial.py --check
python3 -I -B -S trial.py --replay py313.json py315.json
```

Both commands run correctness checks without timing. Replay also
compares regenerated inventories and exclusion diagnostics to each
record. If historical objects are unavailable, select numbered
batches for transfer-only checking with `--check --batch 1` and
repeat with 2 and 3.

## Fresh recordings

Keep the published `sources.json` when reproducing a study. A maintainer
creates that file once with `python3 -I -B -S trial.py --freeze` before
opening the applications. To hash sealed files, add
`--held-directory DIR` where each source is `DIR/CODE/workload.py`.
That step reads only bytes and publishes relative slot hashes. Publish
the freeze before copying the matching applications to
`applications/CODE/workload.py`.

Use regular GIL CPython on one POSIX host. Run one process at a time,
using new filenames only. These commands include both setup boundaries.

```sh
export PYTHONHASHSEED=280173
python3.13 -B -S trial.py --measure --out local313.json
python3.15 -B -S trial.py --measure --out local315.json
python3 -I -B -S trial.py --replay local313.json local315.json
python3 -I -B -S tables.py local313.json local315.json --out LOCAL.md
```

Alternatively, use the following partition instead of one full
measurement. The history part can run with the other slots still
sealed. The numbered parts each require their 33 matching application
sources and no Git access. Combine one of each with identical source
pins and runtime. Use a new prefix and interpreter for the other build.

```sh
export PYTHONHASHSEED=280173
for p in history 1 2 3; do
  python3.13 -B -S trial.py --measure --batch "$p" --out "part313-$p.json" || exit 1
done
python3 -I -B -S trial.py --combine part313-history.json part313-1.json part313-2.json part313-3.json --out combined313.json
```

A missing or rejected application remains visible. Preflight enforces
the finite transfer grammar, input and match limits and a conservative
branch-work rule. This check is specific to trusted workload files.
Do not use it to evaluate arbitrary code or unrestricted expressions.
A method discrepancy stops the run.
