# FirstStep

One CPython extension accepts a trusted Python integer range loop, a byte scan or an initial-state and step pair. The initializer loads one native module. It stores no application state, generated code, index or prior answer between calls. It has no background process. The CPython interface holds the interpreter lock while calculating.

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

## Next comparison

The SHA-256 of the separate K panel checksum list is `e595d8e2b1c1d7a861e4317bb84294340db4d22aa3296cf12f24490fa5408d30`. The panel has six range functions and six byte scans with independent Python solutions. The integrator will publish the candidate, timing boundaries and criteria before opening the files. The earlier 102 examples are development material.
