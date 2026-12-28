# Dynamic placement after a one-cell edit

How much of a live preview needs recomputing when a single capacity changes? A room finder may need three consecutive slots with space for a group. A label preview may need six neighboring columns with enough clearance. Every row independently asks for its earliest valid start in a fixed interval. All rows must stay current after every edit.

The [AH challenger](../challenge/AH/competitor.py) watches each row up to the end of its first fit. When a cell becomes usable, any new earlier fit has to pass through it. When a cell becomes unusable, a repair is necessary only if it breaks the displayed fit. This test compares that implementation with five controls on new applications. Read the [frozen plan](PLAN.md) for the earlier motivation, method identities, measurement boundaries and exact decision rules.

## Run the checks

Start in `benchmarks/general/placement/` in a trusted checkout. Use regular CPython 3.10 or later with its standard library. The synthetic test can run before enrollment. It exercises all five archived routines, checks the independent answer oracle against a direct search, tests exact thresholds and schedule balance, and uses synthetic counters to check successful and failed records.

```sh
python3 -B -S check.py
```

`trial.py --freeze` is a one-time operation for the coordinator. It creates `sources.json` exclusively, hashing the application files without importing them. If the supplied directory holds `A/workload.py` through `CU/workload.py` elsewhere, copy those unchanged directories alongside this README after freezing. Omit `--held-directory` if the applications are already in place. Existing records depend on their original lock.

```sh
python3 -B -S trial.py --freeze --held-directory "$HELD"
```

With the lock and applications present, check the two visible seeds. To inspect just one application add its code, for example `--check A`. The check prints failures and exits unsuccessfully if any of its selected cases fails.

```sh
python3 -B -S trial.py --check
```

## Measure or reproduce a report

Use a quiet Darwin arm64 host, GIL builds of CPython 3.13 and 3.15, automatic garbage collection and a fixed hash seed. Leave Python environment handling enabled for measurement. Pick new output paths. Run the two builds sequentially.

```sh
export PYTHONHASHSEED=280173
python3.13 -B -S trial.py --measure --out py313.json
python3.15 -B -S trial.py --measure --out py315.json
python3 -B -S trial.py --verify py313.json py315.json
python3 -B -S trial.py --replay py313.json py315.json
python3 -B -S tables.py > RESULTS.md
python3 -B -S tables.py --check RESULTS.md
```

An alternative for smaller runs is to choose `--batch 1/9` through `--batch 9/9` or all eleven slices of `--batch I/11` per build. Use a separate file per slice. Supply all files explicitly to `--verify`, `--replay` and `tables.py`. Place records in this directory or a subdirectory using simple relative names. The report labels unrecorded positions as missing. Duplicate positions or inconsistent partitioning within one build are errors.

Verification checks canonical JSON, source identities, assignment coverage, order, positive integer duration prefixes and all other job evidence. It reruns each method once per job without reading a clock and runs the complete schedule for applications with a recorded late method failure. Replay always reruns all rounds. The table command performs verification before reporting. These commands execute trusted Python sources. Checksums can detect accidental drift. They cannot authenticate timings or enforce the absence of look-ahead in another author's code.

## Application contract

Each application supplies a self-contained `CODE/workload.py`. Use no mutable state across calls, input-specific setup at import, outside files, clock, network or precomputed answers.

* `label()` returns a short name of up to 100 lowercase ASCII letters or digits, with single hyphens permitted between words.
* `cases(seed)` returns exactly `{"ordinary": payload, "adverse": payload}`. Use a local `random.Random(seed)` and deterministic generation for integer seeds from 1 through 2³¹−1. Both kinds must vary across the two seeds. Use only seeds 1 and 2 for visible checks.
* `special(payload)` is an efficient application-specific solver that starts fresh. Consume edits in order with no advance inspection of later edits. Include construction and all state changes in the call. Return complete immutable results.

A payload is `("booking", cells, rows, edits)`. All collections below are exact tuples and all numbers are exact Python integers. Booleans and subclasses fail validation.

| Item | Meaning and bounds |
| --- | --- |
| `cells` | 8–4,096 capacities, each in 0 through 2³¹−1 |
| `rows` | 4–192 queries `(a, b, threshold, width)` with `0 ≤ a ≤ b ≤ len(cells)` and threshold and width in 1 through 2³¹−1 |
| `edits` | 4–192 assignments `(i, value)` to a valid zero-based index with a valid capacity |

For each row find the least absolute `s` with `a ≤ s`, `s + width ≤ b` and every capacity in `cells[s:s+width]` at least the threshold. Return `None` if impossible. Empty intervals and widths exceeding the interval are valid. A preview consumes no capacity. Preserve duplicate rows, ties and the original row order. Apply single-cell replacements one by one, including repeated writes of the current value.

The answer is `(frames, final_cells)`. Return one complete tuple per frame, initially and after each edit. Sharing immutable frames is allowed. Require `(1 + len(edits)) * sum(b - a for a, b, _, _ in rows) ≤ 2,000,000`. The plain ASCII Python literals for the input and output are each at most 1 MiB.

## Inspect the evidence

A recording stores the source lock digest, build, partition, execution sequence and per-application jobs under `record.programs`. In a valid job each method's `ns` array starts with the excluded warmup followed by twelve whole-call times in nanoseconds. Digits in `order` refer to Direct, Strong, Optimized, Chart, Special, AH in that order starting at zero. Input and answer digests use `ascii(value).encode("ascii")`. The [independent oracle](operation.py) also reports structural work counts outside the clock.

Failures stay visible. For example, `Special: type-0@2` means the third call produced a wrongly typed answer in frame zero. Only the first two successful readings survive for that method. Other methods still run. A missing or failed control keeps that job out of paired comparisons on both builds and prevents an application verdict. A nonreproducible record is rejected. The complete denominator and incomplete applications appear in the report.

The test targets one-dimensional, independent first fits under replacements. It does not model simultaneous allocations, arbitrary rectangles or changing query definitions.
