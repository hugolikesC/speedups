# Independent audit of a balanced batch comparison

This Python 3.10+ standard-library tool checks stored observations and rebuilds the selection scores. It runs no workload or timer. Use the raw observations with the same interpreter and suite across seeds.

```sh
python3 -B check.py
python3 -B audit.py run1.json > summary.json
python3 -B audit.py run1.json run2.json > pooled.json
```

Use `-` in place of a file to read standard input. The command rejects duplicate JSON object keys and reports malformed data with a nonzero exit code. It writes the report to standard output. The library functions `audit(data)` and `audit_many([data1, data2])` return a new JSON-ready dictionary or raise `ValueError`. A dictionary already decoded by a different JSON loader cannot reveal overwritten duplicate keys.

## Input

Each file contains one object. `check.example()` builds a complete synthetic example in memory.

| Field | Required value |
| --- | --- |
| `methods` | Ordered list of distinct nonblank names |
| `controls` | Seven names, starting with `direct` and `tight`, then `grouped`, `cached`, `onepass`, `bulk` and `compact` in any order |
| `candidates` | Nonempty list of eligible names |
| `reference` | The string `package` |
| `cases` | Nonempty list of objects with distinct `name` strings, integer `n` and `keys`, and a `rounds` list |

The controls, candidates and reference must partition the method names. Normally `1 <= keys <= n`. An empty case has `n = keys = 0`. For `m` methods, store exactly `2*m` measured rounds per case, excluding warm-ups. Each round contains

- `order`, a permutation of all method names in actual execution order.
- `results`, an object with exactly those names as keys. Each value is `[elapsed_nanoseconds, calls]`. Both must be integers. Booleans and floats are invalid. Durations must be positive.

Direct and tight must each call the callback `n` times. Grouped, onepass, bulk and compact require exactly `keys` calls. Cached, package and candidates require between `keys` and `n` inclusive. Every method must occupy every position twice per case. Every ordered pair of distinct methods must occur twice as immediate neighbors within rounds. There is no wraparound or adjacency across rounds.

## Reading the report

Each entry in `cases` records `median_ns` per method, exact doubled values in `median_ns_x2`, and minimum and maximum calls in `call_range`. The `direct` and `control` names identify the faster direct loop and best of the seven fixed methods on that case. `vs_direct` and `vs_control` divide that comparator's median by each method's median. A ratio above one favors the measured method. `beats_direct` and `beats_control` list strict winners. The corresponding `_gt10` lists require a ratio strictly above 1.10.

`methods[name]` contains `total_ns`, `total_ns_x2` and two score objects, `vs_direct` and `vs_control`. Each gives `wins`, `ties`, `wins_gt10`, `geomean`, `worst_ratio`, `worst_case`, `worst_slowdown` and `ratio_of_totals`. The worst ratio is the smallest comparator-to-method ratio. Its reciprocal is the reported slowdown factor and can be below one if the method always won. A ratio of totals divides sums of case medians. `total_direct_ns` and `total_control_ns` sum the case-specific best times.

`ranking` lists only eligible candidates, with `winner` first. The geometric score uses equal weight per case. Every method shares the same product of comparison times and the same root degree. Therefore ordering by the smallest product of doubled method medians is exact. Exact ties break by name. `best_single_control` uses this same rule across controls. `best_total_control` instead minimizes summed medians across the set. The package never enters either selection.

Comparisons use integers and exact fractions. Reported ratios use 64-digit decimal arithmetic before conversion to ordinary JSON numbers. Values outside the finite positive floating-point range and oversized half-integer times use decimal strings. Use doubled integer times to reproduce close decisions.

`audit_many` requires the same method and case names in each run. It keeps every seed's case separate, prefixing names with `1:`, `2:` and so on. With equal case counts each run has equal total weight. The schema has no seed or interpreter identifier, so callers must ensure inputs come from the intended distinct runs. Extra metadata is ignored.

These checks catch inconsistent records and arithmetic mistakes. A plausible replacement time, a false execution order that still balances, or an incorrect callback result can pass. Retain original observations and separate correctness evidence.
