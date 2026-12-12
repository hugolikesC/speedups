# First-hit search over unequal files

[Precommitted design](https://github.com/hugolikesC/speedups/commit/b980464429531089f730a0c49a1b655b9bbb1877) · [Weighted algorithm](../../labs/ranked_search/weighted/WEIGHTED.md) · [All results](RESULTS.md)

A [follow-up on cost uncertainty](uncertain/README.md) checks how independent variation and shared per-file charges affect a fixed search plan.

The optimal deterministic order guarantees at most 6.3802 times the cheapest supplied order on any match set. Randomizing reduces that limit to 5.8931 in expectation. On the actual 32 queries the deterministic order read 24.50 MB. The lottery averaged 24.31 MB, against 23.44 MB for ordinary path order and 21.33 MB for small files first. An optimal worst-case bound can still leave an order poorly suited to the searches people run.

Run `python3 -B report.py` in this directory to score all 253 outcomes using rational arithmetic. It checks the total probability, every singleton expectation, the supplied baselines and both upper bounds for each actual hit set.

Imagine a maintainer asking whether any file in an offline source bundle contains a particular literal. Each file is fetched in full before testing. A successful search stops at the first matching file and a miss reads everything. The cost is the sum of **uncompressed file bytes**, including the matching file. This gives a known unequal cost per candidate, with no timing or hardware assumption.

`plan.json` was frozen at revision `b980464429531089f730a0c49a1b655b9bbb1877` before computing these hits. It fixes the public source revision `7dcd5d357cf0e5ba598617a386a899664e44ed0a`, the file inventory digest, eight priority rules, all 32 literal probes and the comparisons. Path and size metadata were available when designing the workload. No rule uses a match count. All probes are retained with equal weight, including six misses.

The 338 complete files span Python, Markdown, C and C++ under 20 specified roots. Sizes range from 66 to 36,786 bytes, totaling 2,509,154 bytes. Applications include finding particular algorithms, test idioms, imports and documentation terms. The final six probes (`native_shift`) focus on native code, which has no dedicated priority order. This is a deliberate change in source idiom inside one repository, with two misses and one singleton hit in that family.

## What if we want to protect the existing order?

The [follow-up](GUARDED.md) uses a [second bound](../../labs/ranked_search/weighted/GUARDED.md) on extra work relative to a favorite. With at most 10% extra bytes relative to path order, the optimal deterministic plan caps the cost at 20.977 times the best of the eight orders on any possible match set. Path order on its own can reach 10,852.45 times the best. Those are worst-case ratios over possible inputs. Across the 32 actual queries the guarded plan used 22,639,562 bytes, a 3.43% reduction from 23,443,775. Protecting the small-first order at the same cap increased its total by 1.43%.

Run `python3 -B guarded_report.py` to reproduce the two comparisons and every cap. These tests reuse the original input after opening it.

The [timing follow-up](time/RESULTS.md) found a 2.1% shorter warm sweep for the guard on this source tree. Its setup took longer than an entire sweep, and a single prepared byte string was faster on the warm mix.

## Use without Git

Run these commands from this directory with Python 3.10+ and its standard library.

```sh
python3 -B check.py
python3 -B baselines.py > scores.json
```

`fixture.load()` verifies and returns the saved `fixture.json`. Block IDs are zero-based path ranks. `blocks` stores `path`, `bytes`, `offset` (always zero) and Git `blob` ID. `costs` holds those lengths in ID order. `orders` maps names to complete permutations. Each `queries` entry contains a `name`, `family`, case-sensitive UTF-8 `pattern` and sorted matching IDs in `hits`. Trailing spaces in patterns matter. No source excerpts are required to replay the scores.

Use `baselines.evaluate(data, extra_order)` or `python3 -B baselines.py --extra order.json` to score a separately supplied permutation of all 338 IDs. The extra order stays outside the baseline comparisons. The report includes individual queries, families and totals. `best` minimizes the cost of a single supplied order across the group. `best_per_query` adds each query's cheapest supplied result with hindsight. `uniform_fraction` gives the numerator and denominator for a uniform draw among the eight supplied orders, without sampling.

| Group | Natural | Best single | Best per query | Uniform expectation |
| --- | ---: | ---: | ---: | ---: |
| All 32 | 23,443,775 | 21,325,276 | 16,877,801 | 203,197,417 / 8 |
| Six native probes | 6,556,042 | 6,556,042 | 5,724,198 | 64,307,391 / 8 |

Small files first wins overall. Natural path order wins the native subset. The six misses account for 15,054,924 unavoidable bytes in the full set.

## Rebuild from source

With a local Git repository containing the pinned objects, replace `REPO` below with its path.

```sh
python3 -B fixture.py REPO > rebuilt.json
python3 -B check.py --repo REPO
```

The builder checks the declared inventory before requesting any blobs, verifies object IDs and scans literal bytes. The optional check also reads a Git tar archive in memory to verify the hit sets independently. Without Git, checks cover saved digests, metadata, order construction, synthetic matching and independent byte totals. They cannot rediscover matches from the archived IDs alone.

The query weights reflect selected maintenance questions. Actual query frequencies were unavailable. A substring can occur in an example or comment, and absence of an exact spelling cannot rule out use of a library. Indexes, early stopping within a file, compression, caching, setup costs and concurrent reads can change actual work or latency. Results are specific to the declared whole-file model.

## Can two orders have protection at once?

On these 338 files, the smallest common allowance for a fixed order is
22,409 / 11,306, about 1.982×. This protects path order and increasing
file size on every possible query. The sharp
expected factor is about 1.8621×. A 10% allowance is infeasible even in
expectation. The [application](multiple/README.md) and [tables](multiple/RESULTS.md)
derive both thresholds and test tradeoffs against the eight orders.
These figures concern charged bytes. The [planning benchmark](../../labs/ranked_search/weighted/GUARDED.md#how-much-planning-costs)
separately measures the cost to set up a one-order guarantee.
