# Additional edit-stream correctness tests

`audit.py` exports `audit(run)` for any method under the
[edit-stream contract](../../PLAN.md). It returns a JSON-compatible report
with `ok` set to true or raises on a violation. For an isolated regression,
call `regression(run, "nonempty")` or `regression(run, "duplicates")`.
The module imports only the standard library. It generates its inputs
locally and loads no application workloads or other methods.

From this folder, test the reference and four deliberately broken controls
with `python3 -B check.py`. To include the original methods and V, run

```sh
PYTHONHASHSEED=280173 python3 -B check.py \
  ../../A/candidate.py ../../B/candidate.py ../../trie/candidate.py \
  ../../controls.py::indexed ../../controls.py::validate ../V/candidate.py \
  --legacy ../../E/candidate.py
```

Each positional argument is a local Python file exporting `run` or a path
followed by `::function`. The optional `--legacy` check requires both
specific wrong results from the original E. Pass a repaired method as a
positional argument to require a full pass.

## Two short counterexamples

Both use `evaluate(q, read) = read(q)`. Frame and slot numbers start at zero.
These examples also fail on ordinary separately allocated frame containers
without modifying any earlier outputs.

* **No empty request lists.** Start with the 24 string IDs from `"0"` to
  `"23"` all mapped to 0. Request them in order. Then write `"0" = 9`
  while requesting the 16 new IDs `"25"` through `"40"`. Request just
  `"0"` without an edit. Finally set IDs `"3"` through `"23"` to 42 and
  request the original list. Original E gives 0 instead of 9 in slot 0.
* **At most one edit at a time.** Start with `{"0": 0, "1": 1}` and use
  the panel `["0", "0", "0", "0", "1"]`. Request it initially and again
  after writing 11 and then 12 to `"0"`. Write 13 to `"0"` while requesting
  nothing. Request just `"0"` without an edit. Write 14 to `"1"` and request
  the panel again. Original E gives 12 instead of 13 in each of the first
  four slots.

In both cases E holds an old output vector with positions awaiting refresh.
An intervening edit affects an untracked slot. A later singleton request
installs a correct cache entry for that ID while the vector is still stale.
When another edit triggers a partial update, E recomputes the set of missing
positions from cache membership. This drops the unrefreshed positions.
A present cache entry proves nothing about whether its value has been
copied into a separate saved output vector.

## Additional coverage and limits

The suite interleaves two iterators with a common evaluator and initial
mapping. Other streams recycle the producer's frame containers, mutate
some earlier output lists and retain the others. They include changing
read paths with equal answers, omitted and repeated reads, no-op edits,
empty batches, ordered updates, type-only output changes, a 5,003-key
trace and a window crossing 16,384 distinct IDs. A scalar oracle deletes
keys explicitly and checks typed values. Instrumentation can alter adaptive
branch choices, so evaluation and read counts are diagnostic.

The full suite covered 1,447 frames and 108,468 output positions in the
test runs. A, B, indexed, validate, trie and V passed on CPython 3.10.22,
3.13.18, 3.14.8 and 3.15.3. Both original E failures reproduced on all four.
The tests are finite and do not prove correctness for every stream.

The initial mapping stays stable through the end of each iterator. This
matters for implementations that read a large base lazily. In particular A
and B can consult the original mapping after the first yield, so callers
should express subsequent changes through the edit journal.
