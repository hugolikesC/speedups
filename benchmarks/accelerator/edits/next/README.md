# Retest of checked ordered reductions

The [plan](PLAN.md) specifies the comparison and the minimum improvements
required for adoption. The [candidate description](candidate/README.md)
explains how the checked Python and native implementations use the same
editing logic.

Run from this directory in a trusted checkout. Offline record verification
and table rendering use only Python 3.10+ and the local files. Other commands
need GIL-enabled CPython on macOS or Linux, Python headers and a C11 compiler.

~~~sh
python3 -I -B -S study.py --verify py313.json py315.json
python3 -I -B -S tables.py
python3.13 -I -B -S study.py --replay py313.json
python3.15 -I -B -S study.py --replay py315.json
~~~

To collect another pair, keep the published source lock. Use fresh filenames
and run each interpreter separately.

~~~sh
export PYTHONHASHSEED=280173
python3.13 -B -S study.py --measure --out local-313.json
python3.15 -B -S study.py --measure --out local-315.json
python3 -I -B -S tables.py local-313.json local-315.json > local-results.md
~~~

For the original setup only, run the synthetic tests, create the lock once
and publish it before collecting measurements. Use `py313.json` and
`py315.json` for the two original records. Run `tables.py > RESULTS.md`
to render them.

~~~sh
python3 -I -B -S -bb -X dev test_study.py
python3.13 -I -B -S study.py --freeze
python3.13 -I -B -S study.py --check
python3.15 -I -B -S study.py --check
~~~

The synthetic tests use shortened streams, separate seeds and fabricated
duration fields. Both `--check` and `--replay` evaluate the complete
panel without sampling the clock. The parent control code, proposal
and documentation participate in source locks. Keep these files unchanged
to preserve reproducibility.
