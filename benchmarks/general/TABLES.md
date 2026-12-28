# Rebuilding the general screen

Run from this directory in a trusted checkout. The report calls the original [trial](trial.py) verifier in replay mode. That executes each program on both seeds, checks every method's complete answer and input, and checks the six timing samples and their schedule. It does not take new timings. Replay can establish consistency of the record with the source and data. It cannot establish that a recorded duration was observed.

~~~sh
python3 -I -B -S -bb test_tables.py
PYTHONHASHSEED=280173 python3 -B -S tables.py --json screen.json > RESULTS.md
PYTHONHASHSEED=280173 python3 -B -S tables.py --check screen.json
~~~

Use a new path with --json. Running without options prints the same Markdown to standard output. The audit creates temporary synthetic programs and clock records. It never opens the project's real records. Its checks include threshold equality, sub-nanosecond medians, the ordering of almost equal scores and forged evidence.

## Complete register

The fixed [plan](PLAN.md) assigns 99 codes A through CU. Each expects programs/CODE/py313.json and programs/CODE/py315.json. The optional failures.json maps assignment codes to public single-line reasons. A declaration cannot remove a verified pair. Missing or rejected records remain visible with no rank. Missing pairs without an explicit reason are labeled missing. A malformed or rejected record is labeled invalid and causes a nonzero exit after the report is emitted. Fix the evidence or record a transparent failure before treating a screen as final.

The JSON contains assignments, counts, ranking, leads and entries keyed by code. Every entry retains both record statuses and any public reason. Each verified record identifies the source and original file by SHA-256, includes the exact runtime, and points to raw nanosecond samples in the file field. The original seal is record_sha256. Input and answer identities in streams are the original literal digests and lengths. The report checks agreement across runtimes. Use --check to replay and compare the exact canonical JSON bytes.

## Quantities

For each method, median2_ns adds the third and fourth ordered times. The faster reference takes the smaller of these doubled medians separately on each stream. Each ordinary program has two streams, with a total of six per runtime. The two adverse streams remain separate.

Each ordinary aggregate reports wins, ties, losses and a geometric mean. Its product is an exact numerator and denominator in decimal strings. Divide each baseline median by the matching optimized median before multiplying. The rank key is the smaller of the two faster-reference products. Taking a sixth root preserves order. The score field is this root rounded to six decimal places. Assignment order breaks exact ties. Formatting uses integer arithmetic.

The four gates compare the faster-reference product with 64, each ordinary ratio strictly with one, each adverse ratio with one half, and reference_median4_ns with 200000. That last integer is four times the median of six ordinary faster-reference times in nanoseconds. A lead must pass every gate on both runtimes. Rounded display values never enter these decisions.
