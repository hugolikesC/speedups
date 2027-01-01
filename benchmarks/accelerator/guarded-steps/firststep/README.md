# FirstStep

One CPython extension accepts a trusted Python integer range loop, a byte scan or an initial-state and step pair. The initializer loads one native module. It stores no application state, generated code, index or prior answer between calls. It has no background process. The CPython interface holds the interpreter lock while calculating.

[Usage and downloads](USAGE.md) · [First-use study](RESULTS.md) · [Short summary](SUMMARY.md)

## Build and test

Use a local Rust toolchain compatible with the locked dependencies, a C compiler and a standard CPython installation with headers. The recipe builds one stable-ABI file for the current platform. Tests cover CPython 3.10 and later with the GIL enabled. Run the following from this folder in a full checkout with fresh output paths.

~~~sh
python3 -IBS -bb build.py ./target ./local
python3 -IBS -bb test.py ./local
~~~

Run a Python interpreter from `local` or put the file in your environment's module search path. No external runtime library from this repository is needed.

~~~python
import firststep

fees = """def fee(n, price):
    total = 0
    for i in range(n):
        total += price if i < 100 else price + 3
    return total
"""

count = """def count(data, target):
    total = 0
    for x in data:
        if x == target:
            total += 1
    return total
"""

assert firststep.run(fees, "fee", 1_000_000, 7) == 9_999_700
assert firststep.run(count, "count", b"abracadabra", 97) == 5
~~~

The [range](../first-process/native/hybrid/binding/ordinary/command/README.md) and [bytes](../bytes/README.md) readers share `run` and `report`. Passing bytes as the first argument to the chosen function selects a byte scan, with the second argument a signed integer. Plain integer arguments select a range loop. The separate [state-rule interface](../first-process/native/hybrid/README.md) uses `step(source, seed, ticks)` and `step_report`.

## Contract

Use only trusted, isolated, valid ASCII functions in the supported languages. Use exact built-in types and results that fit signed 64 bits throughout. Source may be a string or bytes, up to 131,072 bytes. Byte data is a separate immutable bytes object, up to 100 million bytes. A single invocation can still take time or allocate memory. Use the original Python function for unsupported code. The parser never executes a Python fallback and cannot certify arbitrary source. This is experimental software.

The two reporting functions return `(answer, route, counts)`. Route 0 is an explicit rule, 1 an integer loop, 2 a small direct scan, 3 a compiled byte scan, 11–18 a transition table with one to eight states and 21–28 the sparse version. For a rule or integer loop the counts are individual steps, polynomial advances, exact cycle advances, native steps and proof attempts. For bytes the first four fields count directly interpreted bytes, table input bytes, zero and compiled input bytes. The final count is zero. Counts of table input bytes include neutral bytes.

## Comparison

The [plan](PLAN.md) and [candidate manifest](candidate.sha256) preceded the [twelve new problems](unseen). At a million iterations or bytes FirstStep repaid its first import on every literal loop twice on both systems. Against the better ready Python function in each case, it won four files twice on the Mac and five on Debian. See the [full results and replication steps](RESULTS.md) and the [separate sample tables](linux/TABLES.md) for the Linux environment.

## Rebuild a distribution

The [bundle recipe](package.py) packages the exact released executables and library. It checks them against both raw measurement headers for the target platform, reads dependency notices from the matching [StepFast bundle](https://github.com/hugolikesC/speedups/releases/tag/stepfast-v0.2.0) by pinned digest, and verifies all emitted file contents. The command accepts a platform name, a folder with the three standalone commands, a folder with the measured module, the corresponding StepFast 0.2.0 tarball and an output directory. Use `macos-arm64` or `linux-aarch64`. A local rebuild with different compiler versions or paths can differ in binary digest. For local development use `build.py` and the correctness checks instead.
