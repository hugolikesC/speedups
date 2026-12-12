# Compiled library controls

See the [results](RESULTS.md) and [protocol](PLAN.md) before interpreting these numbers. Every method starts with a fixed set of labels and complete value tuples. All compatible methods finish with the same ASCII bytes and one final newline. Building ordered pairs is included where the library needs them. A different data representation can give a different result.

From this directory, run either command without a compiler or optional libraries. These checks cover the stored observations, workloads and reference bytes.

```sh
python3 -B compare_libraries.py --verify py313.json
python3 -B tables.py
```

To check actual library output as well, use a GIL-enabled CPython 3.13 environment with matching headers, a C11 compiler and the recorded versions of [orjson](https://github.com/ijl/orjson) and [UltraJSON](https://github.com/ultrajson/ultrajson). These are optional comparison tools. The replay tests every exclusion again and checks all methods on all compatible streams.

```sh
python3 -m pip install orjson==3.13.0 ujson==5.13.0
python3 -B compare_libraries.py --replay py313.json
PYTHONHASHSEED=280173 python3 -B compare_libraries.py --measure local.json
```

The last command measures a new run. Use a new filename each time.
