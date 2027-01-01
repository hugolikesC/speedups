# First-use state updates from Python and the command line

This experiment combines the [native compiler](../RESULTS.md) with a bounded search for exact cycles and [proven polynomial blocks](PROOF.md). A short checked interpreter runs the initial prefix. If it discovers an exact interval, the next calculation begins at the proved endpoint. If the discovery budget runs out, the command compiles the remaining loop using the actual state it has already reached. Nothing is learned across invocations.

[Measured results](RESULTS.md) · [Full comparison](TABLES.md) · [Direct CPython calls](binding/README.md) · [Debian ARM64 repeat](linux/RESULTS.md)

## Downloads

[StepFast 0.2.0](https://github.com/hugolikesC/speedups/releases/tag/stepfast-v0.2.0) includes standalone commands, Python wheels, examples and checksums. See the [installation and input guide](distribution/USAGE.md). Mac builds are ad hoc signed and have no Apple notarization. The ARM64 Linux build was checked on Debian 13. Use the [source build instructions](distribution/README.md) for other environments.

## Try a rule

Use the checkout for this folder and the parent compiler files, with a Rust toolchain. The reader expects a limited trusted integer rule file. See [the base command](../RESULTS.md) for the contract. The following commands use a separate output folder.

~~~sh
cargo build --release --locked --target-dir ./build
./build/release/stepfast ../../transfer/d6.py 17 11
~~~

The expected answer is `(1052, 56)`. For the Python interface, save the following example beside [stepfast.py](stepfast.py). The native library filename depends on the platform. Tests cover macOS on Apple Silicon and Debian ARM64 in a virtual machine on that Mac.

~~~python
from stepfast import StepFast

engine = StepFast("build/release/libstepfast.dylib")
rule = b"""def initial(seed):
    return seed, 0, 0
def step(a, b, c):
    return a, b + a, c + b
"""
n = 1_000_000
print(engine.report(rule, 1, n))
assert engine.run(rule, 1, n) == (1, n, n*(n-1)//2)
~~~

The report splits the count into interpreted, polynomial, cycle and native ticks. The proof count is a separate diagnostic. A repeated state must match every field. The final offset within a known cycle can reuse an observation from this call. Polynomial observations only select a proof attempt. Every jump requires an exact identity, branch conditions over the whole interval and bounds on all arithmetic.

Only use trusted libraries and local rules. Stay within signed 64-bit integers including intermediates. Use one terminal tuple return, at most 16 fields, 96 names per rule, up to 4,096 expression and statement visits during validation, and at most 100,000,000 ticks. The executable also checks a size times step count limit. Avoid assuming that any arbitrary Python source is a rule. The Python benchmark harnesses deliberately execute trusted fixtures.

## Check a build

~~~sh
python3 -IBS -bb check.py build/release/libstepfast.dylib
python3 -IBS -bb ../generate.py ./build/release/stepfast --cases 256
rustc --edition 2021 -Funsafe-code --test proof_test.rs -o ./build/test-proof
./build/test-proof
~~~

Replace the dynamic library filename when using another platform. The Python checks include concurrency, partial jumps, native resumption and failures that must be caught even after taking a shortcut. Binary preparation, command launch and first call from an existing process are distinct costs.
