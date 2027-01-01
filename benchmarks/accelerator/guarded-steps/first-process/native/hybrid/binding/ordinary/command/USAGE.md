# LoopRun 0.1.0

Use the command when you already have a small, isolated Python function that loops over a range of integers and returns a number or tuple. The input file is read as a restricted language. The command does not start Python, import modules, change the source or remember a previous run. Only use trusted, valid programs you understand.

## Try it

Choose the archive for your platform and verify it against the release checksum list. Extract that archive and open its directory. On a Mac use `shasum -a 256 -c SHA256SUMS` for the contents. On Debian use `sha256sum -c SHA256SUMS`. Run the included example.

~~~sh
./looprun fees.py fee 1000000 7
./looprun --report fees.py fee 1000000 7
~~~

The answer is `9999700`. The first hundred items cost seven each, and the other 999,900 cost ten each. The program reads the function `fee` from `fees.py` and supplies the arguments in order. To try a shorter job, change `1000000` to `10`. The answer becomes `70`.

The report adds a line before the answer. The first four counts are individual steps, proved polynomial advances, exact cycle advances and compiled steps. Their sum is the number of iterations. The fifth is the number of proof attempts. For this million-item example the command took 262 individual steps and covered 999,738 by proof. A different loop may execute every step.

## Write a supported function

- Put the chosen function first. Use a trusted plain ASCII file up to 131,072 bytes, standard line endings, four spaces per indentation level, ordinary positional arguments and one statement per line. Follow the example in `fees.py`. The remaining file may contain independent functions with simple headers.
- Use plain signed decimal integers on the command line. Inside the function initialize scalar variables, write one `for` loop over the builtin `range` and return one integer or a tuple. Limit the range to 100 million iterations. Leave the index and range name alone.
- Use addition, subtraction, multiplication, floor division, remainder, integer comparisons, conditional expressions, `if`, `elif` and `else`. Use logical operators in tests. Every intermediate must fit a signed 64-bit integer. Avoid chained comparisons, side effects, decorators, globals, objects, floats, nested loops, early exits and other calls.
- A refusal produces a diagnostic and a nonzero exit status. Valid Python outside this subset may be declined or interpreted differently. The parser cannot validate every assumption. Compare with the original on representative small inputs. Keep a separate Python solution for unsupported functions.

## Builds and evidence

The Apple Silicon executable is ad hoc signed and has no Apple notarization. The Linux AArch64 executable was tested on Debian 13. The downloads are experimental research software. They have no background process or installer.

The first-use comparison used a frozen build before distribution. This release adds an input check for unusual ASCII control characters, including form feed, which can change Python indentation. No timed file needed the extra check. See [source, instructions and limitations](https://github.com/hugolikesC/speedups/tree/main/benchmarks/accelerator/guarded-steps/first-process/native/hybrid/binding/ordinary/command) for the details, including the original timing method. The archive includes dependency notices.
