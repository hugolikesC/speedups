# A cold comparison after the output lifetime fix

The [physical release audit](../lifetime/README.md) explains why a
suspended generator can hold an old list even when its result dictionary
has the correct boundary entries. This secondary test reruns the original
four controls, the minimal [release fix](../lifetime/release.py) and
`speedups.batched.map_batches`. The original [comparison](../PLAN.md)
retains its original implementation and roster.

The given batch may be longer than the storage limit. Temporary space
can grow with its number of distinct requests. All three scratch variants
must call the evaluator once per distinct ID absent at the start of the
batch and reuse the same last K distinct IDs across batches. The package
also checks plain string IDs, plain lists, capacity and the callable. A
StopIteration raised inside an evaluator cannot silently truncate the run.

## Controls and interpretation

All six methods use the [original whole-stream clock](../measure.py), two
warmups, twelve balanced timed rounds and uncharged answer verification.
Every timing starts cold and collects all the output lists. Testing whether
a caller could release a row earlier is a separate experiment. The
reference-count probe is specific to ordinary GIL-enabled CPython. Peak
allocated bytes can vary independently of the set of retained answers.

The two stages, two seeds, capacities, interpreters, controls and reporting
rules match the [primary plan](../PLAN.md). Every workload name, ordered
input and answer fingerprint, frame count, request count and deterministic
work counter is checked against the archived originals. Both additional
methods must match the original scratch counts. Measurements on this
checkout are separate from clean installation tests.

## Reproduce from the repository root

~~~sh
python3 -B benchmarks/batched-cache/package/compare.py --check
python3 -B benchmarks/batched-cache/package/report.py
PYTHONHASHSEED=280173 python3 -B benchmarks/batched-cache/package/compare.py --stage apps --capacity 16 > rerun.json
python3 -B benchmarks/batched-cache/package/compare.py --verify rerun.json
~~~

Add `--repeat` for the second seed. Use `--capacity 64` for the
larger cache. The additional `--stage source` requires the public
Git history to regenerate inputs. Reading the published tables and
verifying records from the checkout do not require Git history.
