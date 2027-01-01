# Can one extension repay its import on a new problem?

**On twelve new million-unit problems, the original Python loops took 14.87× as long in total on the Mac and 22.99–24.26× in Debian. Every original loop lost twice.** Letting Python choose the faster of the original and a separately written solution changed the outcome. The extension retained 4 of 12 wins on the Mac and 5 of 12 in Debian. It missed the [declared breadth requirement](PLAN.md) on both.

[Try the examples](USAGE.md) · [Mac tables](TABLES.md) · [Linux tables](linux/TABLES.md) · [New functions and controls](unseen) · [Audit](audit.py)

## Where the time went

Each row divides the sum of twelve Python medians by the sum of twelve candidate medians. Both counts the files which were individually faster on **both** passes. One unit is a range iteration for K1–K6 and a byte for K7–K12. Results refer to the million-unit panel unless a length is given. The two systems share a physical Apple Silicon machine.

| What runs | Mac ratios | Both | Debian ratios | Both |
| --- | ---: | ---: | ---: | ---: |
| Original loop versus import and answer | 14.87, 14.87 | 12 | 22.99, 24.26 | 12 |
| Better ready Python versus import and answer | 5.29, 5.43 | 4 | 7.45, 7.56 | 5 |
| Better ready Python versus first call after import | 6.53, 6.85 | 6 | 7.87, 7.97 | 6 |
| Better Python process versus new Python process using the extension | 1.48, 1.45 | 5 | 3.92, 3.89 | 8 |
| Better Python process versus standalone command | 3.89, 3.77 | 12 | 8.08, 8.47 | 11 |
| Prebuilt unchecked C versus standalone command | 0.94, 0.83 | 1 | 0.67, 0.72 | 3 |

The Mac averaged 4.65 and 4.60 ms per first answer including import, versus 24.59 and 24.95 ms for the better ready Python function. Import alone averaged about 0.86 ms. In Debian those answers averaged 3.57 and 3.36 ms, versus 26.61 and 25.38 ms. Its imports averaged 0.19 and 0.17 ms. These are averages of per-file medians. Each total preserves the weight of expensive cases. No result from a second call contributes to these numbers.

## The breadth test

The plan required a ratio above two twice, at least nine repeated wins and at least four repeated wins in each family. For tenfold breadth it required two totals above ten and eight repeated tenfold wins, at least four per family. The first-use test against better ready Python met neither set of conditions. Only K2 and K4 won by more than ten both times on the Mac. Debian also cleared that threshold on K12.

| Import included | Mac ratios | Repeated wins | Debian ratios | Repeated wins |
| --- | ---: | ---: | ---: | ---: |
| Six ranges, one million each | 7.01, 6.98 | 2 of 6 | 9.04, 9.23 | 2 of 6 |
| Six byte scans, one million each | 0.72, 0.72 | 2 of 6 | 1.30, 1.30 | 3 of 6 |
| All twelve at 64 | 0.0072, 0.0074 | 0 | 0.030, 0.032 | 0 |
| All twelve at four million | 7.77, 7.89 | 5 | 8.88, 8.88 | 7 |

The [wind simulation](unseen/k2.py) and [coin dispenser](unseen/k4.py) retain order-dependent state. Their independent controls still process every step. Both dominate the Python total. [Packed decimal validation](unseen/k12.py) and [bit counting](unseen/k8.py) can use a table with a single state. The same four files won on both systems. Debian also won [keypad travel](unseen/k10.py).

The worst range result was [paving](unseen/k1.py). A short periodic sum reduced the Python cost so far that the extension took 945× as long on one Mac pass and 599× as long on one Debian pass. For bytes, [price spread](unseen/k11.py) can stop once it finds the minimum followed by the maximum. Its control searches from both ends in built-in code. The extension took about 1,391× as long on one Mac pass and 708× as long on one Debian pass. Those ratios compare milliseconds to microseconds. Input distributions can dramatically change this shortcut.

## How to use the evidence

- For a running Python program with a costly supported loop, compare `firststep.run` with the best implementation already available. If the loop takes microseconds, keep that implementation. Tiny inputs lost on both systems.
- For a one-off terminal job, the [standalone commands](USAGE.md) avoid interpreter launch. They won many more whole-process comparisons. The prebuilt dedicated C executables retained lower aggregate times on both systems.
- The [earlier step rules](../first-process/native/hybrid/unseen), [range functions](../first-process/native/hybrid/binding/ordinary/command/unseen) and [byte functions](../bytes/unseen) are development cases. The tables show them separately. Including them in the decision would reuse evidence that helped shape the implementation.

## Audit trail

The [module](https://github.com/hugolikesC/speedups/commit/c8c35227) and [protocol with checksums](https://github.com/hugolikesC/speedups/commit/41cd542e) preceded the [opening of K](https://github.com/hugolikesC/speedups/commit/dd0592d4). The two passes reverse job and method order and change seeds and input bytes. Each pass uses 104 jobs with six methods and three repetitions. [Mac data](measurements) and [Debian data](linux/measurements) contain 7,488 observations combined. Every one of 208 paired jobs matched on source, data, answer, method order, path and diagnostic work. The audit regenerates the 46 dedicated C sources from the pinned inputs and compares their digests. Individual timing records contain the verified answer at job level. As with any recorded timing, the audit cannot independently reconstruct elapsed time.

The Mac ran CPython 3.15.3 with Apple Clang 21. The two-CPU Debian 13 ARM64 VM ran CPython 3.13.5 and GCC 14.2 on the same machine. Both used Rust 1.100.1. These are different software environments on one processor family. The Python child uses an isolated interpreter without site initialization. First use includes the import, parsing, any compilation, calculation and Python result, starting with the source and input bytes in memory. The command clock includes process launch, reads, output and exit. Each generic tool is installed in advance. The C executables are built per file ahead of timing. The OS file cache may be warm. The plans, tools, examples and tests are experimental and limited to trusted inputs.

From this directory after following the [build instructions](README.md), run

~~~sh
python3 -IBS -bb audit.py verify --extension ./local
python3 -IBS -bb audit.py tables
~~~

The first command also runs both trusted references and compares the supplied module's first answers and diagnostic counts. Omit `--extension` to run the reference replay without a build. The second checks the tables, sources, input digests, shapes, schedules and cross-platform agreement without rerunning the functions. To time new samples, put the three matching commands in a directory called `commands`. The [collector](experiment.py) needs a C compiler and Rust version information. Choose a new destination and keep it separate from the recorded samples.

~~~sh
python3 -IBS -bb experiment.py 1 ./local ./commands ./new-run
python3 -IBS -bb experiment.py 2 ./local ./commands ./new-run
~~~
