# Finding a shortcut on the first process launch

**At ten million updates StepFast beat precompiled C on six of the ten new programs on both passes. At one million updates C kept the lower total.** The primary million-step test also missed its target against [StepRun](../RESULTS.md), the earlier compiler. The previous command took 1.044× and 1.147× as long. We had required more than 1.10× twice.

[Try a rule](README.md) · [4,000-character account](SUMMARY.md) · [Decisions](PLAN.md) · [Complete tables](TABLES.md) · [Proof](PROOF.md) · [Raw observations](measurements)

## How long a caller waited

These rows use all ten [new files](unseen), each run from a fresh command. Entries are mean milliseconds per file, using the median of three launches for each method. The last two columns show the ratios of the totals on each pass, in order. Above one favors StepFast. The Python control is the faster of a direct loop and an independent solution for each job. Both C controls already had a dedicated executable for the file.

| Ticks per file | Better Python | StepRun | StepFast | Checked C | Unchecked C | Python / StepFast | Unchecked C / StepFast |
| ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 8 | 34.19–35.70 | 10.57–11.18 | 9.60–10.76 | 8.40–9.09 | 8.86–9.54 | 3.32×, 3.56× | 0.89×, 0.92× |
| 1,000,000 | 122.89–123.38 | 20.05–20.43 | 17.81–19.21 | 17.22–17.34 | 16.98–18.21 | 6.40×, 6.93× | 0.95×, 0.95× |
| 10,000,000 | 800.86–809.65 | 65.59–69.05 | 50.61–53.02 | 59.74–61.00 | 61.53–61.93 | 15.11×, 16.00× | 1.17×, 1.22× |

Across the complete A–F collection, StepFast finished ahead of the better Python **command** on 252 of 252 jobs, against unchecked C on 76 of 252. These totals cover two passes of 54 programs at eight and a million updates, with the final 18 programs also run at ten million. The earlier 44 files were available during development. The ten new files were opened after [the freeze](https://github.com/hugolikesC/speedups/commit/509d6604). All are synthetic simulations.

## Which jobs made the difference?

- In the [ice cream calculation](unseen/f8.py) a weekly update changes the number of possible pairs. Both long runs executed 38 concrete updates, proved a block and advanced the remaining 9,999,962 days. The average daily change alone would give the wrong answer. The proof covers the changing rate and position in the week.
- The [photo gallery](unseen/f1.py), [page layout](unseen/f3.py) and [battery](unseen/f6.py) each skipped over 99% of their long jobs. The three share no application formula. The [proof checker](proof.rs) checks the chosen path and all operations, including rejected intervals near a change in behavior.
- The [picnic walk](unseen/f10.py) skipped zero updates on either pass. At ten million the command took up to 1.51× as long as unchecked C. The [fare calculation](unseen/f2.py) also skipped nothing and finished within about 1.2% of unchecked C on both long trials. A win against Python on such a file can come from compilation alone.

In aggregate on the new long jobs the engine advanced 40,006,915 and 40,010,832 of 100 million ticks by proof. The remainder went to concrete interpretation or native execution. The eight previously known E files also exercised exact cycles. Both methods use observations made inside the current call only.

## Inside an existing Python program

For one million ticks on the ten new files, the fresh [ctypes wrapper](stepfast.py) took 9.66–10.45 ms per job including imports, compared with 75.30–76.66 ms for the better ready Python function. That is 7.21–7.94× in total and **four of ten** individual wins on both passes. With the binding loaded but no rule submitted, the total ratio rose to 17.69–18.89× and five jobs won twice. Four files crossed 10× on both passes with the library loaded. Neither comparison met the six-file criterion for a broad tenfold gain.

At eight ticks the better ready function averaged 5.87–6.22 microseconds. A fresh binding averaged 5.90–5.93 milliseconds. All ten favored Python. Even at ten million ticks a short formula can take a few microseconds. We kept launch and in-process costs separate and followed up with a [direct CPython extension](binding/README.md).

## Verification and limits

The recorded setup used one Apple Silicon Mac, macOS 27.3, Rust 1.100.1, Apple Clang 21.0.0 and CPython 3.15.3. Tools were already installed and file pages could be warm. Installation is a separate expense. A clean StepFast release build with dependencies present took about 49 seconds in development. No trained profile, stored answer or previous compilation of an input is used by StepFast.

Use trusted files and [build the engine](README.md) before running a replay. The Python tools execute trusted study code. The executable itself reads a restricted integer language. Arithmetic outside the signed 64-bit contract can be rejected. The unchecked C control only runs after its checked counterpart has returned the expected result.

~~~sh
python3 -IBS -bb audit.py verify --library ./build/release/libstepfast.dylib
python3 -IBS -bb audit.py tables
~~~

The full check recreates both answers to every problem, all schedules and generated C source hashes. With the optional library it also recomputes the work breakdown. The second command verifies the recorded tables and file identities without repeating the calculations. Neither reruns the timers.

To repeat the timings, place the two executables together in a directory and invoke `python3 -IBS -bb trial.py main 1 scratch COMMAND_DIR LIBRARY_PATH`. Supply actual local paths, repeat for pass `2` and run both passes for `long`. Preserve the original records. See the [timing harness](trial.py) and [fixed source identities](candidate.sha256) for details.
