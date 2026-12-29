# Check the two-stage map

Use Python 3.10 or later and a trusted copy of [the checker](../tools/check_stages.py). The first command checks the source tree with the standard library. The second explicitly compiles a temporary extension on a supported GIL-enabled CPython with headers and a C compiler.

~~~sh
python3 -I -B -S -bb tools/check_stages.py
python3 -I -B -S -bb tools/check_stages.py --native
~~~

For a trusted wheel already installed in a fresh virtual environment, use its interpreter. Leave site packages enabled. The first command checks the installed Python code and any packaged extension. The second also requires the extension. Neither installs or builds anything.

~~~sh
.venv/bin/python -I -B -bb tools/check_stages.py --installed
.venv/bin/python -I -B -bb tools/check_stages.py --installed --native
~~~

The checker compares every returned position and exact type with direct composition. Cases include all nine pairs of integer, text and byte keys, mixed and custom values, collisions, changing distributions and batches larger than the tables. Separate checks cover callback order, early failure, repeated jobs, native dispatch, one-stage maps and integer ranking.

Callback counts illustrate reuse on a small working set. Evictions and missed repetitions can change them. The installed check reads the package's `RECORD` to detect mismatched files. Always verify the origin of a wheel before loading native code. These checks collect no timings.
