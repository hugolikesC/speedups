# Checked live rankings on the published sets streams

Read the [TopK guide](../../../docs/ranking.md) for the API and the
[measurement plan](PLAN.md) for the comparison. This repeats 34 known
streams on the installed algorithm and the original controls with
matched input checks. It includes the first answer separately.

Use a trusted checkout and the Python standard library. From the
repository root, run the portable API suite with

~~~sh
python3 -B -m unittest discover -s tests -p test_ranking.py
~~~

For the comparison run these commands from this directory. Set the
interpreter names to your local installations. The harness reads the
checkout's package directly.

~~~sh
py13=python3.13
py15=python3.15
export PYTHONHASHSEED=280173
python3 -I -B -S -bb check.py
"$py13" -B trial.py --verify py313.json py315.json
"$py13" -B trial.py --replay py313.json
"$py15" -B trial.py --replay py315.json
"$py13" -B tables.py
~~~

The small harness checks use artificial clock readings. Verification
regenerates the reference data and checks the recorded evidence,
orders and all duration fields. Replay additionally runs the five
methods and checks all retained answers. Neither establishes timing
provenance. The report checks both complete recordings before rendering
Markdown to standard output.

## Collect new measurements

Use a separate clean copy with the original sets files intact. The
new manifest, recordings and report must have fresh destinations.
These commands refuse to replace existing outputs.

~~~sh
"$py13" -B trial.py --freeze
"$py13" -B trial.py --check
"$py15" -B trial.py --check
"$py13" -B trial.py --measure --out py313.json
"$py15" -B trial.py --measure --out py315.json
"$py13" -B tables.py --out RESULTS.md
~~~

Use the hash seed above and regular CPython without `-I`, `-E` or
`-O` for measurements. Keep other large tasks idle. The untimed
check also runs the [independent ranking audit](../AU/audit.py)
against the package. Keep findings from these familiar workloads
separate from results on new applications.
