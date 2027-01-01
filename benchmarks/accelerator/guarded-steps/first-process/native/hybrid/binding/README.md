# Direct calls from CPython

`stepfast_native` accepts the same trusted integer rules as [StepFast](../README.md). It returns a tuple of Python integers. To reduce what the interpreter must import for one call, a small C extension passes the input bytes directly to the existing shared library. The GIL is released for the engine call. Every request has independent state.

[Measured first-use cost](RESULTS.md) · [Per-program comparisons](TABLES.md)

For an ordinary integer function with a range loop, see [Instant Loop](ordinary/README.md).

## Build a local copy

Use normal GIL-enabled CPython 3.10 or later with development headers, a C compiler and a recent stable Rust toolchain. From this directory on macOS or Linux, use a new output directory.

~~~sh
cargo build --release --locked --manifest-path ../Cargo.toml --target-dir ./build
case "$(uname -s)" in
    Darwin) library=libstepfast.dylib ;;
    Linux) library=libstepfast.so ;;
    *) exit 1 ;;
esac
python3 -IBS -bb build.py --library "build/release/$library" --dest local
python3 -IBS -bb verify.py local
~~~

The [build recipe](build.py) copies the shared library and the original Python wrapper next to the extension. On macOS it can set the local library name and apply an ad hoc signature on that copy. Keep these files together. Verify any installation source before loading native code.

## Run one calculation

Save this as a script in the newly created `local` directory. When using a wheel you can import the module from your environment.

~~~python
import stepfast_native as steps

rule = b"""def initial(seed):
    return seed, 0, 0
def step(change, speed, distance):
    return change, speed + change, distance + speed
"""
print(steps.report(rule, 2, 1_000_000))
~~~

The final state is `(2, 2000000, 999999000000)`. Use `steps.run(rule, seed, ticks)` for just the tuple. Both functions take three positional arguments. A request can fail with `TypeError` for an incompatible type, `ValueError` for a rejected value, rule, work limit or checked arithmetic error, or `RuntimeError` for an internal engine failure. The [C header](stepfast.h) describes the ABI for native callers.

Use only small trusted rule files that meet the [reader's restrictions](../../RESULTS.md). Python here describes a limited input language. The engine checks signed 64-bit arithmetic and can reject calculations that ordinary Python could finish with unbounded integers. The benchmark scripts execute their trusted reference fixtures as Python.

See [the timing plan](PLAN.md) and [comparison harness](measure.py). From this directory, run `python3 -IBS -bb measure.py local 1 scratch` and repeat with `2`. Each output file must be new.
