# FirstStep with proven skips

[Results from 10,176 observations](RESULTS.md) · [Short account](SUMMARY.md) · [Audit](audit.py)

This successor to [FirstStep 0.1.0](../README.md) combines its Python interface and three command languages in two builds from the same engine. A call analyzes only the current program and input. Five additions can remove work before a native loop runs.

- [Strided sums](floors.rs) recognize constant strides and independent totals of linear expressions, including a final floor division or remainder by a constant. Summing the quotient uses a decreasing sequence of divisors. Checking both endpoints bounds every affine intermediate. Checking the sign change catches a counter overflow even if the final value would fit.
- [Periodic control](projected.rs) omits a field from the cycle key only if it is an isolated additive counter. Matching all remaining fields proves the future path repeats. Each phase is checked for overflow at its furthest translated occurrence, including the last incomplete period. A jump clears the prior search history.
- [Inert input](sieve.rs) proves which byte values execute no assignments and cannot fail for any incoming state. It filters those values while retaining the order of all others. A density estimate can turn off the shortcut. A hard cap prevents retaining more than an eighth of the stream or eight MiB.
- [Common resets](reset.rs) prove that almost every byte sends all table rows to the same state with the same increments. An uninterrupted gap then needs one control reset. Its total contribution is counted once per input byte. The histogram preserves the weighted sum and final state. It cannot recover individual frequencies for labels with equal effects.
- [Fixed states](lib.rs) check every possible next byte after a real prefix. All 256 outcomes must succeed and leave every field unchanged. Otherwise the engine can resume the original loop from the actual state. A failed speculation cannot hide an error on real input.

The [build recipe](build.py) links the same readers, expression compiler, interpreter, range driver, transition builder and CPython interface as the earlier experiments. It inserts the new rules at explicit locations in temporary copies and checks that each edit matches once. Earlier releases and their source manifests remain reproducible.

## Build and check

Use a full source checkout with GIL-enabled CPython 3.10 or later, its headers, a C compiler and Rust compatible with the locked dependencies. Run in this directory with fresh output paths.

~~~sh
python3 -IBS -bb build.py target local test
./local/tests
python3 -IBS -bb build.py --existing target local module
python3 -IBS -bb build.py --existing target local command
python3 -IBS -bb check.py local --command local/firststep
~~~

The Rust tests enable overflow checking. The Python checks exercise 102 earlier programs, including both text and bytes input, replay 208 previously recorded answers, and compare 720 generated examples to ordinary Python. They also include invalid inputs, counter overflow at an intermediate position and a failing byte immediately after the final proof attempt.

## Try one command

~~~sh
./local/firststep --report range ../unseen/k1.py solve 34155955 1000000
./local/firststep --report range ../unseen/k5.py solve 34155959 1000000
./local/firststep step ../../first-process/native/hybrid/distribution/position.py 1 1000000
printf 'abbaabbb-a' > sample.bin
./local/firststep bytes ../marks.py records sample.bin 98
~~~

The first two results are `(79334038462, 103499904)` and `(472222, 28473)`. The other commands give `(1000000000000, 2000001)` and `(5, 2)`. The optional diagnostic line contains a route number and five work counts. In Python, import `firststep` from this build and use the [same four functions](../README.md) as before. Keep the earlier module in a different folder.

| Route | Method |
| --- | --- |
| 0 or 1 | Earlier rule or range engine |
| 4 or 5 | Direct strided sum for a rule or range |
| 6 or 7 | Repeated control with independent totals for a rule or range |
| 2 or 3 | Short byte scan or compiled scan, possibly following a real prefix |
| 8 | Fixed state proved for every next byte |
| 9 | Scan only the bytes that might change state |
| 11–18, 21–28, 31–38 | Ordinary, sparse or common-reset table with one to eight states |

For rules and ranges the five counts give interpreted steps, polynomial or strided steps, cycle steps, native steps and proof attempts. The proof count refers to the original polynomial search or one successful strided proof. It excludes tests for a cycle. For byte scans the fields are interpreted input bytes, table input bytes, proven skips outside tables, compiled input bytes and zero. The first four counts always sum to the requested length. They do not count internal diagnostic probes as consumed input.

Use trusted, valid, isolated source within the [earlier input contract](../README.md). Only the supported integer subset is accepted. Checks can decline a shortcut or the entire program. This is research software. The SHA-256 of the [transfer panel's checksum list](sealed.sha256) is `89fbd7b7ef3ad1ad8dd60c1c47b288f1dfcfc3f16f00b5fc049627e999e2c1b9`.
