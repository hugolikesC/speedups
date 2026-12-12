# Does the installed API keep the prototype's gains?

The [package implementation](../../../speedups/validated.py) checks previous
reads like the [V prototype](../retest/V/README.md). It handles Python's
strict bytes warnings explicitly. All four suites were public before this
comparison. This is a descriptive packaging test following the
[failed primary and twelve secondary methods](../retest/SUMMARY.md).

## Results

On CPython 3.15.3 the package completed the 24 initial observations in
51.38 ms versus 60.76 ms for direct evaluation. The retest took 36.13 ms
versus 46.08 ms. Direct execution still won 14 of 24 initial observations
and 12 of 24 retest observations. The two source-history pairs took 8.80
versus 24.80 ms and 6.60 versus 24.63 ms. The prototype and package totals
were within 0.5% on each of these four suites. Small differences at this
scale could change sign on repetition.

On the retest, direct execution, simple validation and the package took
46.08, 42.37 and 36.13 ms respectively. The [last-read loop](../controls.py)
and the package made exactly the same calls and reads. On the second source
pair the simple loop took 6.71 ms, leaving little room to improve validation
itself. The default [TrackedMap](../../../docs/tracked.md) enforces capacity
and input checks outside this API's contract.

[Short report](SUMMARY.md) · [All tables and raw trials](RESULTS.md) · [API and examples](../../../docs/validated.md)

## Protocol

The checkout's package and all comparison implementations run inside the
same process. Each timing includes setup, cold state, every edit and the
full ordered lists. The [same timer](../measure.py) as the two earlier
comparisons runs two warmups and ten balanced measured calls per method.
The five methods each appear twice in each position and every ordered
pair of distinct methods occurs twice as immediate neighbors. The clock
excludes input generation, result checks and the separate pass that counts
work. Output types and values, ownership of lists and input preservation
are checked. Recorded counts for direct and validating methods are also
compared with the earlier reference data.

The initial and retest splits use both seeds of the [first](../README.md)
and [second](../retest/README.md) twelve-stream suites. Imports replays
[the earlier Git tasks](../N/README.md). Editions replays [the later
ones](../retest/N/README.md). Those two splits require the public Git
history to regenerate. Report verification is offline.

~~~sh
python3 -B benchmarks/changes/validated/compare.py --check
python3 -bbB -m unittest discover -s tests -p test_validated.py
python3 -B benchmarks/changes/validated/report.py
PYTHONHASHSEED=280173 python3 -B benchmarks/changes/validated/compare.py --stage retest > trial.json
python3 -B benchmarks/changes/validated/compare.py --verify trial.json
~~~

Use `--repeat` for the second seed. Other stages are `initial`, `imports`
and `editions`. Verification checks the recording digest, source hashes,
work, rounds and trial schedule and rejects six deliberate mutations.
Measurements used ordinary bytes handling. Correctness tests exercise
both that mode and strict errors on implicit bytes comparisons.
