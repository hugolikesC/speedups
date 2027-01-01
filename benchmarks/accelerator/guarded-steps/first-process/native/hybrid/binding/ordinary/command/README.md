# LoopRun

Read an isolated Python integer loop from a file, build a state transition and compute one answer. The command is a Rust executable. It uses [StepFast](../../../README.md) for proof, cycle checks and native compilation. It does not launch Python or run the rest of the file.

[Download LoopRun 0.1.0](https://github.com/hugolikesC/speedups/releases/tag/looprun-v0.1.0) · [Measured results](RESULTS.md) · [All Mac timings](TABLES.md) · [All Linux timings](linux/TABLES.md) · [New files](unseen)

## Distribution and reproducibility

The [download guide](USAGE.md) explains the standalone command. Use `python3 -IBS -bb release.py ./dist-target` to build the distribution version. Its one extra input check rejects unusual ASCII controls before selecting the function. In a review, a form feed after the leading spaces of a later helper reset Python indentation and hid a second definition from the original parser. That violates the independent-function assumption. The release checks the reproducer and both supported line endings. The timed source and its digest list remain unchanged so the original comparisons can be audited.

To create a binary bundle, use the corresponding [StepFast 0.2.0 archive](https://github.com/hugolikesC/speedups/releases/tag/stepfast-v0.2.0) for its dependency notices. The [packager](package.py) checks the archive digest and only takes files under its notices directory. The example below is for macOS. For Debian ARM64 substitute `linux-aarch64` in both places.

~~~sh
python3 -IBS -bb release.py ./dist-target
python3 -IBS -bb check.py ./dist-target/release/looprun --cases 512
python3 -IBS -bb package.py macos-arm64 ./dist-target/release/looprun stepfast-0.2.0-macos-arm64.tar.gz ./archives
~~~

The frozen build instructions below reproduce the original benchmark command. Use the distribution version for new input.

## Build

Use a trusted source checkout, standard CPython for the build helper, and a Rust toolchain compatible with the locked Cranelift version. From this folder, build into a new directory.

~~~sh
python3 -IBS -bb build.py ./local
./local/release/looprun ../applications/g3.py solve 5 100
./local/release/looprun --report ../applications/g3.py solve 5 100
~~~

The video filter uses radius seven in this example. The expected answer is `1444`. The extra line from `--report` counts concrete updates, polynomial advances, cycle advances, native updates and proof attempts, in that order. Only the first four add up to the actual number of iterations.

## Write a program

Save this example as `fees.py`.

~~~python
def fee(n, price):
    total = 0
    for position in range(n):
        if position < 100:
            total += price
        else:
            total += price + 3
    return total
~~~

Run `./local/release/looprun fees.py fee 1000000 7`. The first hundred items cost seven each. The rest cost ten each. The total is `9999700`.

## Accepted input

Use trusted, isolated, valid ASCII Python source, no encoding declaration, at most 131,072 bytes. The selected definition must come first, optionally after comments or a short single-line triple-quoted file description. Additional independent functions with simple headers can follow the selected definition. They supply no global values or callbacks. The command is a parser for a restricted language and cannot check all assumptions about arbitrary Python files.

- Use ordinary named positional parameters with plain signed decimal integers on the command line. No decorators, default values, annotations or keyword arguments. Use four spaces per indentation level. Write a single scalar assignment per line.
- Initial assignments set up integer values. Use one `for` loop over the builtin `range` with one, two or three positional integer expressions. The step cannot be zero. Do not assign to the index inside the loop or shadow `range`. The range length is captured once. Negative strides and empty ranges are supported.
- The body accepts scalar assignment, integer augmented assignment, `if`, `elif` and `else`. Arithmetic may use addition, subtraction, multiplication, floor division, remainder, unary minus and conditional expressions. Comparisons and short-circuit logical operators are available in tests. Do not chain comparisons. Finish with optional scalar assignments and one return of an integer or a tuple of integers.
- No Python objects or floating point, collection lookups, external names, arbitrary calls, side effects, exceptions, early returns, `break`, `continue` or nested loops. The complete job must fit signed 64-bit arithmetic and the [engine limits](../../../README.md). Use at most 16 initial names and 16 carried fields. A valid Python program can be declined.

## Translation

The [lowering code](lower.rs) uses the original rule reader to parse the header, arithmetic, range and final expressions. It evaluates the initial assignments using checked integer operations. A value initialized outside the loop can be substituted only if no arm of the body assigns it. Variables that change become part of the state. If the index is needed, the transition advances it by the true stride and avoids an unnecessary overflowing increment after the final iteration. A variable first assigned in the body can be returned through a separate output field when all paths assign it. The final expressions run once on the resulting state. The program returns a nonzero exit status for a detected error.

The test scripts invoke Python on the trusted fixtures. Run `python3 -IBS -bb check.py ./local/release/looprun` to compare the executable with CPython. The [measurement plan](PLAN.md) includes actual first C builds as well as already installed dedicated C programs.
