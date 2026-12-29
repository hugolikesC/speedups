# Try one real job in a fresh process

Download [try_first.py](https://github.com/hugolikesC/speedups/releases/download/v0.21.0/try_first.py) and run it with the Python interpreter that already has a `speedups-lab` 0.20.0 or 0.21.0 wheel. The [installation guide](../../docs/first-install.md) covers both portable and platform wheels. The one file needs only Python 3.10+ and the installed package. The tool performs no installation, native compilation, tuning or network requests.

```sh
python -I -B try_first.py
python -I -B try_first.py --job number --size 64 4096 65536 --unique
python -I -B try_first.py --bundled --rounds 3 --json first-run.json
```

By default the tool normalizes repeated text labels and compares `tuple(map(convert, items))` with `map_once` across 16, 1,024 and 65,536 positions. `--job number` calculates a parcel rate in cents. `--unique` gives each built-in input a distinct value. Use `--bundled` with the matching native wheel to add `map_bundled`. It fails clearly if the extension is missing and never attempts to build one.

## Use your own code

Save a **trusted local Python file** such as `quote.py`. This example converts quantities to prices and supplies a direct application loop.

```python
def make(n, seed):
    return tuple(1 + (seed + i) % 64 for i in range(n))

def convert(quantity):
    return quantity * (125 if quantity < 30 else 105)

def direct(items):
    return tuple(q * (125 if q < 30 else 105) for q in items)
```

```sh
python -I -B try_first.py --file quote.py --size 24 4096 32768 --seed 73 --rounds 4 --json quotes.json
```

- `make(n, seed)` supplies exactly `n` items in a plain tuple. Load real local data here if appropriate. The same arguments must produce the same values in the same order in every process.
- `convert(item)` must be a pure function of the value. It must return an immutable answer. Equal calls can be skipped. Do not depend on object identity or how often the callback runs.
- `direct(items)` is optional. Supply the fastest existing implementation you would actually use for this job. It must return the complete plain tuple, including order and exact types. Without it, the direct arm uses `tuple(map(convert, items))`.
- Inputs and results may use plain `int`, `float`, `complex`, `bool`, `str`, `bytes`, `None` and nested plain tuples. This lets the checker compare types and values independently of object sharing. Equality-based reuse is intended for repeated plain integers, strings and bytes. Other values can take the direct path.
- Keep module setup independent of the method. Do not import Speedups in the workload. Put the code in one file, use standard library dependencies, and locate files relative to `__file__` when appropriate. Each invocation gets a fresh interpreter. The file's top level and `make` execute once per observation. `convert` runs again during checks.

**The file is executable code with your permissions.** Interpreter isolation prevents accidental imports from the current directory and `PYTHONPATH`. It is not a security sandbox. Only use locally reviewed code. The tool has no telemetry and sends nothing over a network. A workload you provide can still read, modify or transmit data. Avoid side effects, interactive input and native writes to standard output. Application logs are suppressed. The optional JSON file includes seeds, counts, timings and method names. It omits the workload path, item values, answers and their comparison digests. Treat aggregate timings and counts as potentially sensitive.

## Read the results

The **launch** column is the end-to-end local measure. It starts just before creating a new Python process and stops when the parent receives a ready byte. It includes interpreter startup, parsing this script, common imports, the application file, input creation, package import when used, all computation and signaling. The answer is retained in the worker. The **inner** clock measures the same job after input creation, starting immediately before the package import or direct calculation. Both clocks stop before correctness checks, diagnostic transfer and process exit. These clocks do not include shipping the answer to another consumer.

The parent locates an existing wheel once, outside both clocks. Workers use the same interpreter with `-I -B -S` and append the installed package directory explicitly. This skips site startup hooks and avoids writing bytecode. Standard library and package bytecode may already exist. Operating-system caches and file data may be warm even though the process is new. Installation time and the overhead of the parent command itself are excluded.

Each round runs every order of the selected methods once for each size. Round one uses the chosen seed, default 73, and each subsequent round adds one. Two methods give two observations per method per round. Adding the third gives six per method. With two default rounds and three sizes, the tool starts 24 processes, or 108 with `--bundled`. Use `--size 4096 --rounds 1` for a quick check. `--timeout` sets the maximum seconds per worker, including post-run checks.

The tool reports all measured sizes. Compare **direct median divided by method median**. A ratio above one favors the method. A ratio below one means direct was faster. W/T/L counts paired wins, ties and losses against direct in the same order block. The distinct count uses Python set equality and may vary by seed. A few observations or a ratio near one are weak evidence. Repeat on a quiet machine. Prefer the direct code where it wins.

After the ready signal, the worker checks the complete reply against a fresh conversion of every item. The parent also compares input and result identities across all processes for the same size and seed. An inconsistent job, wrong answer, import error, crash or timeout aborts the comparison. The optional `--json NEW` records the ordered integer-nanosecond observations and aggregate tables only after all checks succeed. Existing files are never overwritten.

## Check the tool

The separate test file exercises order balance, typed comparison, invalid jobs, redaction, loss reporting and output safeguards using controlled fixtures. It needs neither a wheel nor live measurements.

```sh
python -I -B -S test_try_first.py
```
