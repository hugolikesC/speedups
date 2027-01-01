# Can a first invocation pay for compiling the rule?

The [previous candidate](../PLAN.md) tries to prove that many steps can be skipped. Here the command takes a different route. It reads two integer rules in text, emits a checked WebAssembly loop, runs it once and exits. No result, training data, generated module or program-specific installation should carry across launches.

## What is fixed before opening the new programs

The 24 programs in [panels A to C](../programs) are available during development. A separate contributor was asked to supply 12 more in a fourth panel, D, with independent Python solutions, a range of iteration patterns and 64-bit intermediate values. The contributor knows the problem class. This is a small transfer test, with no random sampling of real projects.

Freeze the [reader](reader.js), [compiler](engine.js), both commands, controls, [schedule](schedule.py) and this decision rule before the person doing the integration examines D. Retain every file. If any program fails, publish the case and the reason before changing a candidate. Do not silently remove slow or unsupported inputs. Report development and transfer separately.

## First-run cost

Every timed observation launches one process. The parent starts the clock before process creation and stops when the command has exited and the parent has collected the answer and diagnostic streams. Require a successful exit, empty diagnostics and the exact decimal tuple from a direct execution of the trusted Python program. Each observation starts from a file, seed and tick count. Count file handling, parsing, building the starting state, checking, all per-rule compilation, calculation and formatting. None of the commands may use a previously compiled copy of a specific rule.

- **Ordinary** runs [a small launcher](control.py) in CPython 3.15 with `-IBS -bb`. It reads the source as bytes, compiles it in memory and calls the original function once per tick.
- **Specialist** uses the same Python launcher and the supplied independent solution.
- **Stepfile** uses [the macOS executable](main.c) embedding the two fixed compiler sources. The operating system supplies JavaScriptCore.
- **Node** uses the same compiler on Node.js, reading its two source files at each invocation.

Installed runtimes, filesystem pages and system libraries can be warm. In particular Python can read its normal standard library bytecode. This removes the artificial cost of an empty standard library cache in the [earlier study](../PLAN.md). The independent Python controls can use arbitrary precision. The two candidate commands have a narrower shared contract, including 64-bit arithmetic. This is a comparison of complete commands, not a timing of one instruction, a drop-in change to Python or an estimate of power consumption.

The normal use case is an installed command opening a new file. Building or downloading the generic executable, obtaining Python or Node, and writing input programs are outside that boundary. Report first installation separately where possible. A new command always builds its own rule-specific module. No command may load an answer from disk or use a worker from a prior launch.

## Development observations before freezing

On one pilot of all 24 development programs at a million steps the first embedded build averaged about 192 ms per invocation. It gave the expected answers but took longer than the average independent Python solution in the previous study. A six-program trial of splitting the module into 4,096-step calls did not resolve that problem. The same six programs took roughly 48 to 77 ms under Node in a subsequent quick trial of the original loop, after an earlier, slower initial Node launch. These exploratory numbers motivated choosing Node as the primary command. The published test still includes the embedded command. There is no fixed runtime selected per input and no claim for the development observations.

## Fixed comparisons

Use 8 and 1,000,000 ticks for all 36 programs. Also use 10,000,000 for D to see whether large gains arrive only on long jobs. The first seed is 73,012,961 and the second 18,520,049, each plus the zero-based index within A, B, C, D in numeric filename order. In each group shuffle cases. Use three independently shuffled blocks of all four methods on each case. Reverse the entire order of cases and observations for the second seed. Keep the original nanoseconds.

For each program and pass, take each method's median. Use the lower of the two Python medians as a strong comparison which can choose the best algorithm after seeing the results. Also show both controls separately. Report sums of medians for each method per pass, ratios of those sums, counts of individual wins and worst losses. Give each program one job. Report large wins on both seeds, including failures. Ratios above one favor the candidate.

**Primary result** — The portable Node command against the faster Python control, on D at one million ticks, including process startup. A gain requires a ratio over 1.10 on both passes. A broad tenfold result requires a ratio over 10 on both passes and at least seven of the 12 individual jobs over 10 on both. Treat the macOS executable, the other lengths and panels A to C as separate comparisons. Failure at eight ticks is relevant even if long jobs win. These tests cannot establish a universal improvement or an advantage over an installed native specialist.
