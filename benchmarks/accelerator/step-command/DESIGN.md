# Does a compiled command advance a schedule sooner?

Compare the complete process lifetime to [the earlier package study](../periodic/LAUNCH.md). Use the [pilot](https://github.com/hugolikesC/speedups/tree/ce9e470399898d659859e6d14a6805f2e4883803/benchmarks/accelerator/step-command) only to develop the input handling and tests. No pilot timing determines the final choice.

## Development and selection

Twelve complete solvers use arbitrary precision with a 4,096-bit guard on powers or states. Twelve checked solvers can decline instead of silently losing precision. Each receives a validated state vector, an ordered list of simultaneous updates, and a count of individual steps. A complete solver must return every field on the study cases. A checked solver may refuse but every returned field must agree. First pass the 704 common cases, 192 additional tests, and each package’s own checks. Fix errors before timing. The [input generator](cases.py) uses an independent matrix reference, literal recurrence for small horizons and the checked Python package.

Use all 24 familiar programs at 12, 4,096, 200,000 and 10¹⁵ steps with one development seed per program. The screen measures one calculation after input decoding with no saved plan. Record five shuffled blocks on each job for 11,520 calls. Select the complete method with the smallest sum of the 96 job medians. For each checked method add the selected complete median to its own median whenever it declines a job. Use the lowest such total only if it saves at least 5% over the complete solution alone. Break ties alphabetically. The [scoring code](screen.py) specifies these decisions. It records refusal counts in each group.

Commit the release source, development ranking and fingerprint of the 24 reserved applications before opening them. Validate both the native and Python replies against the independent calculation. Record any fallback on the comparison inputs separately from elapsed time.

## Command timing

Measure 24 new schedules and 24 familiar ones, each with four horizons. These use 12, 200,000, two million and 10¹⁵ individual ticks. Familiar jobs use a different seed from development. One command consumes a prepared JSON job and emits only the final array. Each run creates a new process.

* A uses the selected Go program.
* B uses the same Go input and output code. Run the fastest complete solver when A tries checked arithmetic or the second complete solver otherwise.
* P uses the normal public Python 0.25.0 wheel, which checks all coefficients and sizes.
* D loads the matching direct Python program and applies its literal updates. Do not run this at 10¹⁵.
* X uses the fixed specialist in Go on the 24 familiar schedules only. It shares one control binary with B.

Use five interleaved blocks for each job. On pass two reverse both job and within-job order, keep the same native binaries and switch Python from 3.13 to 3.15. This yields 8,160 measured launches. The timer covers process creation, loading the input and program, any parsing and planning, result capture and process exit. Preparing jobs, compiling and installing the software, and verifying answers are excluded. File pages and installed bytecode may be warm. Use one Apple Silicon Mac.

Report per-job medians, sums of medians, wins, ties, losses and extreme ratios separately by horizon and application set. Test for at least twice the speed in total and no individual loss larger than 10% on either pass, separately by rival and horizon. An advantage over Python includes implementation and startup costs. The compiled controls help test whether the numerical method also matters at this boundary.
