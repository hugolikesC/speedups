# Faster checked row output

The [plan](PLAN.md) fixed one development comparison and one confirmation. The [chosen method](CHOICE.md) combines direct copies of safe ASCII with direct integer formatting. The [fresh results](RESULTS.md) compare it with the previous native writer and the best direct implementation for each application. The [package guide](../../../../docs/fastrows.md) explains when to use it.

From this directory, run the recording checks without a compiler or optional dependencies.

```sh
python3 -B select_rows.py --verify development.json test-313.json test-315.json
python3 -B tables.py
```

For a full replay use a local C11 compiler and matching headers on regular GIL-enabled CPython. Each recording builds its own extensions in temporary storage. The audit tests error handling and recovery independently of the timings.

```sh
python3 -B select_rows.py --audit
python3 -B select_rows.py --replay development.json test-313.json test-315.json
PYTHONHASHSEED=280173 python3 -B select_rows.py --measure test --out local.json
```

Run measurements on an otherwise quiet machine. Each writer starts fresh with the extension already loaded. These figures omit installation, compilation and import. They measure a sequence of value tuples under a known label layout. See the [library comparison](../libraries/PLAN.md) for a separate question about matching that byte format with general encoders. The independent [allocation probe](H/README.md) measures transient and retained memory. Its clock is separate from the timing trial.
