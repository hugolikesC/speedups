# Reviewing a package across releases

Which public symbols changed? How many of those have little evidence in
the tests? Which module should we inspect first? This offline transfer
case uses the public `speedups` package and its own tests. The source
changes are real. The page requests and reviewer policies are synthetic.

Run from this directory with Python 3.10 or later. The first command uses
only the numeric fixture and the standard library. The second additionally
verifies that a local checkout with the pinned history regenerates every
fixture byte. It never checks out, imports or executes a historical file.

```sh
python3 -I -B -S -bb check.py
python3 -I -B -S -bb check.py --rebuild ../../..
```

## Work supplied to an engine

`workload.cases(seed)` returns a dictionary with two samples in the
[request protocol](../PLAN.md). Each is `(initial, count, compute, frames)`.
There are 72 input slots and 343 possible questions. Each of 16 snapshots
gets five pages, one landing page and four category pages. The seed rotates
the category order. Different seeds still use the same source history.

| Case | Requests | Distinct page/question pairs reached | Max depth |
|---|---:|---:|---:|
| `project-release` | 4,560 | 17,846 | 7 |
| `project-review` | 7,440 | 25,648 | 7 |

The counts come from a fresh memo per page with seeds 1 and 2. Release
uses all public declarations and asks for at least one mentioning test.
Its four section pages keep only a few project totals. Review requests the
project and category cards every time. Its five audiences in order are
all symbols with one mention, top-level with one, package exports with
two, methods with one, then all symbols with two. Both streams have 87
changed module slots across 15 transitions. Review also changes policy
on all 79 page transitions. Repeated heading and footer IDs need complete
ordered replies.

Each module supplies its current and comparison API, pairs of symbol ID
and mentioning test ID, number of tests and number of assertion sites.
The comparison API is an explicit current input. On the first revision
it equals the current API. After that it describes the immediately
preceding package generation. The final two slots select the view and
minimum number of mentioning tests.

Each module has four helper questions and thirteen integer statistics.
These count visible symbols, additions, modified records, removals,
undocumented symbols, symbols below threshold, added or modified symbols
below threshold, tests, assertion sites, tests mentioning a visible
symbol, implementation lines, branch sites and modules with any change.
Test and assertion totals include the whole associated suite once a module
has a visible symbol. For example, the last all-symbol snapshot has 66
symbols, 127 tests and 115 tests mentioning a visible symbol.

Each category and the whole project sum the statistics. If any symbols
fall below threshold, a further question selects the module with the
largest such count, breaking ties by smallest ID. Seven detail questions
then follow that module. Without a winner they return `None`. A change in
the winner switches the dependency of each detail. Additional branches
skip inactive test evidence and checks for changed symbols.

## References and timing boundary

`workload.expected(sample)` recomputes the complete replies from the
known schema without calling `compute`. It uses the same fused reducer
as the two application-specific factories below. `check.py` compares
that reducer against a separate recursive evaluation of `compute`,
including **every** question on every page, exact types and old replies.
A hand-calculated example also exercises removals, edits with no requests,
hidden evidence changes and policy reactivation.

- `direct(initial, count, compute)` rebuilds all module summaries and
  aggregates on every requested page in one specialized pass.
- `edited(initial, count, compute)` lazily maintains one current table per
  encountered audience, at most four views times two thresholds. A module
  edit discards its data in all tables. The next use of a table recomputes
  its dirty modules and affected totals. No previous editions are indexed.

Both provide `.apply(edits, requests)`. They know the application schema
and ignore the opaque callback. Report them separately from generic
engines. Callback counts are inapplicable to these controls.

Use the same online timing boundary for all engines. Construct the engine,
supply only the current edits and requests, retain all replies and release
the engine before stopping. Exclude fixture loading, history traversal,
syntax extraction, discovering edits, page generation and verification.
This tests answering questions from supplied facts. It cannot measure
end-to-end analysis of a source checkout.

## Provenance and limits

The fixture ends at `939ae55328d5d373cb7f65e5e14990fb50d3ddf1`. Take the
last 16 first-parent changes to `speedups/*.py` or `tests/*.py` and replace
the newest commit with the pin after verifying equal projected trees.
This avoids sampling mostly unchanged package files at documentation
and benchmark commits. The 50,719-byte JSON contains commit IDs, numeric
facts and hex-encoded integer records. It contains no source text,
symbol spellings, authors, dates or paths. Its SHA-256 is
`5cb8a166df870feddf5e4d3e7b673a37e4969ae329f435206fd27b59dc5d228e`.

The fixed 14-module inventory in `check.py` groups reuse, record processing,
range operations and scheduling. Module IDs follow its alphabetical order.
Test files match module stems, with `test_bytepairs` assigned to `bytepair`
and `test_numpy_ranges` also assigned to `ranges`. The parser sees only
regular Python files on this allowlist. All symbol and shape ordinals are
assigned per module on first encounter.

- Public definitions are direct, non-underscore functions, classes and
  methods. The package view follows explicit relative imports and
  `__all__` including the methods on those classes. It ignores runtime
  rebinding, decorators, inheritance and generated declarations.
- The record captures symbol ID, declaration shape, method/export/docstring
  flags, line span and branch-site count. Classes use their explicit
  constructor body if present. Shapes include parameter names that accept
  keywords, counts of positional-only and defaulted arguments, keyword
  optionality, variable argument flags, kind and async status. A change
  means any change in the visible record. An implementation edit with
  equal measured facts can disappear. Removal counts on this growing
  history are zero.
- Line spans include the definition line. Branch sites count conditionals,
  loops, exception handlers, comprehension clauses and match cases in
  the syntax subtree. Assertion sites count assert statements and calls
  to attributes starting with `assert`. A mention is a loaded name or
  attribute spelling in a `test_` function or method, counted once per
  test and symbol. Aliases can hide matches and shared names can inflate
  them. These statistics describe syntax. They cannot establish executed
  coverage, API compatibility or test quality.
