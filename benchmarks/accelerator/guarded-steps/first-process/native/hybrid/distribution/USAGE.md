# StepFast 0.2.0

StepFast takes a small integer loop and computes its final answer. Each call parses a new input. It can prove a shortcut, find a repeated state or compile the remaining work locally. No background service or application-specific cache is needed.

This is an experimental tool for small trusted local inputs. Verify the download against the release checksum list. Install only the file for your operating system and processor. Mac binaries use ad hoc signatures and have no Apple notarization. Use the source build if local policy prevents running a binary. The platform wheel is for standard, GIL-enabled CPython 3.10 or later. Use the same architecture as the interpreter. The wheel contains the Python interfaces. The command archive also includes standalone commands, examples and a C header.

## Python

Install the downloaded wheel in an isolated environment with `python3 -m pip install --no-index --no-deps ./NAME.whl`, replacing `NAME.whl` with the filename. In the extracted command archive you can also run `python3 -IBS -bb example.py` directly. This example passes the original source of an ordinary integer function.

~~~python
import instant_loop

source = b"""def total(n):
    s = 0
    for i in range(n):
        s += i * i
    return s
"""
print(instant_loop.report(source, "total", 1_000_000))
assert instant_loop.run(source, "total", 1_000_000) == 333332833333500000
~~~

The function needs plain integer arguments, one outer loop over the builtin `range`, local integer assignments, optional branches and a final integer or tuple. Use isolated plain ASCII definitions. No decorators, mutable objects, function calls in arithmetic, captured state, imports, early exits or reliance on global values. Unsupported input or intermediate overflow can raise an exception. This API accepts source and has no automatic fallback to executing arbitrary Python. Passing arguments to existing functions directly can be cheaper for short loops or when there is a good formula.

## A state update

~~~python
import stepfast_native

rule = b"""def initial(seed):
    return 0, seed

def step(height, rise):
    return height + rise, rise + 2
"""
assert stepfast_native.run(rule, 1, 1_000_000) == (1000000000000, 2000001)
print(stepfast_native.report(rule, 1, 1_000_000))
~~~

With the archive extracted, change to its directory. Run `./stepfast position.py 1 1000000` to print the same tuple from a command. `./steprun` is the earlier native compiler for comparison. `stepfast.StepFast()` exposes the original ctypes interface in Python.

Both interfaces check signed 64-bit arithmetic. Use at most 16 live state fields, 96 names per rule, 131,072 source bytes and 100 million iterations. A limit on syntax and total work also applies. Keep all files of an extracted directory together. The report counts concrete, polynomial, cycle and native iterations. Their sum is the requested number of updates. Proof attempts are counted separately.

See the [source and measurements](https://github.com/hugolikesC/speedups/tree/main/benchmarks/accelerator/guarded-steps/first-process/native/hybrid). The release includes dependency notices. Timing depends on the program, the platform and how much computation follows the initial setup.
