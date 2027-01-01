# One pass over an actual file

[Results](RESULTS.md) · [4,000-character account](SUMMARY.md) · [Timing decisions](PLAN.md)

Can one installed command read an ordinary Python byte loop and a new file, check the arithmetic and compete with a purpose-built reader on the first request? The [range loop study](../first-process/native/hybrid/binding/ordinary/command/PLAN.md) generated each input inside the calculation. Here the input must be read from a separate file. No saved table, prepared index, warmed worker or previously compiled version of the application is available to the generic command.

## Development cases and controls

The [twelve development cases](examples) are small synthetic problems. Each file contains a function over bytes, followed by a separate hand-written control. Python builtins, regular expressions and other standard-library methods are allowed in the control. The [C adapter](cc_bytes.py) translates a trusted function into a separate executable for the file. Compile it with checks first and verify every answer before using the unchecked build for comparison.

An independent contributor prepared twelve more source files. Their ordered checksum list has SHA-256 `efc8c4562464948acc53d2f1bfb77c27c291e2587be11fd6e34578b9b81dfa20`. The integrator froze the implementation and comparison before opening [the files](unseen). The [Mac tables](TABLES.md) and [Debian tables](linux/TABLES.md) include the short jobs, strongest Python control and dedicated C executables. These cases only test a restricted family of byte scans.

## Try it

Use a trusted checkout, a compatible Rust toolchain, ordinary CPython and the locked dependencies in the [native engine](../first-process/native/hybrid/Cargo.toml). From this folder, use a fresh build directory. The following command runs the [line ending counter](examples/i2.py) over its own source.

~~~sh
python3 -IBS -bb build.py ./build
./build/release/bytestep examples/i2.py solve examples/i2.py 7
./build/release/bytestep --report examples/i2.py solve examples/i2.py 7
python3 -IBS -bb check.py ./build/release/bytestep
~~~

The positional arguments are source file, function name, input file and integer seed. The result is one integer or tuple. The optional first line from `--report` identifies the route and file length. `--native` forces the direct compiler comparison. No index or previous result is needed. The reader loads the whole input into memory, up to 100 million bytes.

The [examples](examples) illustrate the supported subset. Choose the first function in a trusted, valid ASCII source file up to 131,072 bytes. It takes bytes and one plain signed integer. Initialize scalar variables, loop once over the byte argument and return an integer or a tuple. Use four spaces, simple assignments, comparisons, branches and ordinary integer arithmetic. Leave the input and the loop item unmodified. Initialize any carried value before the loop. The reader allows up to 16 initial fields including the seed, and 16 output fields. No calls, lists, floats, early returns, side effects, global variables or nested loops. All arithmetic must fit signed 64 bits. Programs outside these assumptions can be refused or interpreted differently. Use checks against ordinary Python before relying on an answer.

## Reproduce the results

The [design](PLAN.md) gives the timing boundaries. From a checkout containing the specified public revision, run `python3 -IBS -bb inputs.py ./inputs` once. Use `python3 -IBS -bb measure.py 1 ./build/release/bytestep ./inputs ./results` and repeat with pass 2. You need an optimizing C compiler for the controls. The Python harness runs the trusted fixture functions.

Use `python3 -IBS -bb audit.py tables` to check archived schedules, measurement digests, generated C source and results tables. Run `python3 -IBS -bb audit.py verify --command ./build/release/bytestep` to replay the reference answers and execution routes. Use `--inputs ./inputs` to reuse matching input files. Both platforms use identical inputs and answers. The compact raw records are available for [macOS](measurements) and [Debian](linux/measurements).
