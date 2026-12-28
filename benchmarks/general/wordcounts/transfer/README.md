# Whole-document word ranking

See [the frozen protocol](PLAN.md) for the exact problem, selection rule, clock boundary and exclusions. The driver uses trusted local source files, including the parent directory's controls.py and incremental.py and the existing public history fixture. No network, checkout or third-party package is needed. Run from this directory in a matching repository revision.

## Replay

The standalone synthetic check supplies its own temporary methods, streams, fixture and artificial clock. It never opens published application modules or result files. It exercises the choice gate, schedules, tamper detection, malformed streams, incorrect answers, split assembly and rendering.

~~~sh
python3 -I -B -S -bb check.py
export PYTHONHASHSEED=280173
python3.13 -B -S trial.py --verify development-313.json test-313.json test-315.json
python3.13 -B -S trial.py --replay development-313.json test-313.json
python3.15 -B -S trial.py --replay test-315.json
python3.13 -B -S tables.py
~~~

Verification checks the canonical JSON encoding and SHA-256, local pins, audit references, supplied denominators, exact selection, expected timing orders and positive integer durations. Replay also reruns the corresponding untimed eligibility checks, regenerates input and output digests and compares all replies to the oracle. The recorded clock samples are never regenerated on replay. Hashes detect drift. They cannot establish authorship or prove how or when a run occurred.

## New experiment

Use a fresh records directory. All records are created exclusively. The default records directory is this script's directory. Pass the same optional --entries DIR and --streams DIR each time to use alternative source locations. These contain CODE/candidate.py and CODE/workload.py respectively. An optional --failures FILE at freeze accepts a JSON object mapping excluded slot codes to public reasons. Unsubmitted files receive missing status. Do not run concurrent measurements.

~~~sh
export PYTHONHASHSEED=280173
mkdir run
python3.13 -B -S trial.py --records run --freeze
python3.13 -B -S trial.py --records run --check development
python3.13 -B -S trial.py --records run --measure development --out run/development-313.json
python3.13 -B -S trial.py --records run --choose run/development-313.json
~~~

Publish sources.json, eligible.json, development-313.json and choice.json before the next step. Public source pins should be independently recorded at the original freeze. A rerun after opening cannot recreate the original blind selection.

~~~sh
python3.13 -B -S trial.py --records run --check test
python3.13 -B -S trial.py --records run --measure test --out run/test-313.json
python3.15 -B -S trial.py --records run --measure test --out run/test-315.json
python3.13 -B -S trial.py --records run --verify run/development-313.json run/test-313.json run/test-315.json
python3.13 -B -S tables.py --records run > run/RESULTS.md
~~~

For recovery, the two full test measurement commands can be replaced with these six fixed parts per interpreter. Decide before measuring. Preserve completed outputs and disclose retries. Keep the same interpreter build and machine within each set.

~~~sh
for v in 13 15
do
    for i in 1 2 3 4 5 6
    do
        python3.$v -B -S trial.py --records run --measure test --part "$i" --out "run/p-3$v-$i.json" || exit 1
    done
    python3.$v -B -S trial.py --records run --join run/p-3$v-?.json --out "run/test-3$v.json" || exit 1
done
~~~

Each clock row stores a stream ID, warm order and scored passes. Each scored item is an ordered triple of method, first nanoseconds and total nanoseconds. The case metadata in eligible.json and checked.json stores vocabulary size, k, snapshot and byte totals, rank changes and fingerprints. The input digest covers both ordered sections with 8-byte big-endian counts and lengths and then k in the same format. The answer digest covers all k IDs for every snapshot in order as 8-byte big-endian integers. This preserves a compact independent replay target without embedding any document or answer history.
