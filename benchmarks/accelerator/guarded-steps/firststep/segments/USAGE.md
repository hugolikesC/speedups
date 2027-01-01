# FirstStep 0.2.0

FirstStep accepts three small languages for integer calculations. Load a single module into CPython or use one standalone command for all three. You supply source text and input, never a previously trained index. The tools do no work in the background. They keep no compiled function, state or answer for the next request.

## What changed

The new engine can sum some quotients and remainders whose divisor changes, follow repeated states even while counters grow, and combine equivalent byte transitions. It checks the conditions on the current request. The Python entry points are the same as in 0.1.0. The new bundle replaces three executables with `firststep` and a choice of `range`, `bytes` or `step`. Existing scripts that call the older commands need that change.

## Choose a download

Get the [FirstStep release](https://github.com/hugolikesC/speedups/releases/tag/firststep-v0.2.0) and its SHA256SUMS file. Select ARM64 on macOS or AArch64 on Linux. Verify your file against the listed SHA-256 before using it. The two formats serve different uses.

- The wheel installs only `firststep` and its package metadata and notices. Use a GIL-enabled CPython 3.10 or newer. The macOS test covers CPython 3.10 through 3.15. The Linux test covers Debian 13 with CPython 3.13.5. The Linux package uses the system C library and carries a platform tag without a manylinux portability claim.
- The matching compressed bundle contains the same module, one standalone command, four example scripts and dependency notices. Extract it and work from that folder. The command runs without Python. The module and example driver use Python. The Mac builds have local ad hoc signatures and no Apple notarization. Local policies can restrict loading downloaded native code.

To install from the directory holding one matching wheel in a fresh virtual environment, run

~~~sh
python3 -m venv .venv
.venv/bin/python -m pip install --no-index --no-deps speedups_firststep-0.2.0-*.whl
~~~

## One request in Python

~~~python
import firststep

source = """def cubes(n):
    total = 0
    for i in range(n):
        total += i * i * i
    return total
"""
print(firststep.run(source, "cubes", 10000))  # 2499500025000000
~~~

Use `firststep.run(source, name, *integers)` for a range function and `firststep.run(source, name, data, seed)` for a byte scan. For an explicit pair named `initial` and `step` use `firststep.step(source, seed, count)`. To include diagnostic counts use `report` or `step_report`, respectively. Both return `(value, route, work)`. The [interface guide](https://github.com/hugolikesC/speedups/tree/firststep-v0.2.0/benchmarks/accelerator/guarded-steps/firststep/segments) describes each count.

## Try the bundle

These examples check a fee schedule, count matching bytes and runs of the same marker, and sum successive odd numbers.

~~~sh
python3 -IBS -bb example.py
./firststep range fees.py fee 1000000 7
printf 'abbaabbb-a' > sample.bin
./firststep bytes marks.py records sample.bin 98
./firststep step position.py 1 1000000
~~~

The commands should print `9999700`, `(5, 2)` and `(1000000000000, 2000001)` respectively. Place `--report` before `range`, `bytes` or `step` to print the route and five work counts before the answer. For example, `./firststep --report range fees.py fee 1000000 7` shows the work used to calculate the fee.

## Limits

Use trusted isolated functions only. Inputs must satisfy the documented subset. The readers do not import or run general Python. Use ASCII source, exact built-in integers, immutable bytes and signed 64-bit intermediate values. Source is limited to 131,072 bytes, loops and scans to 100 million units, and the state to at most 16 fields. Source complexity limits can cause an earlier refusal. Python calls hold the interpreter lock. Unsupported syntax, invalid arithmetic or a rejected shape needs a separate solution.

A literal loop can be much slower than a formula, a built-in or a purpose-built executable. Check your own first request. The [recorded comparisons](https://github.com/hugolikesC/speedups/blob/firststep-v0.2.0/benchmarks/accelerator/guarded-steps/firststep/segments/RESULTS.md) include those losses and distinguish a new process from a first import.
