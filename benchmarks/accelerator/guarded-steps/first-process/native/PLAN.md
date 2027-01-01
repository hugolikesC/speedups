# Will native compilation pay for itself on first use?

The [previous trial](../PLAN.md) compiled integer rules to WebAssembly in a new JavaScript runtime. Switching to a standalone command lets us ask the same question without paying for the JavaScript host. StepRun reads the file, parses two rules and uses Cranelift to build one native loop in the process that returns the answer. The command knows no program-specific facts in advance. There is no saved code, compiled rule, model or resident worker.

## Before opening the new programs

Panels A through D are development data for this phase. In a pilot an early native build completed all 144 development jobs at 8 and 1,000,000 ticks on both of the previous seeds. Each observation agreed with the archived answer. The ratios to earlier Python medians were encouraging, but pilot commands were timed separately. They do not qualify for the results below.

A contributor prepared eight new trusted programs E1 through E8 using the same interface. Their contents remain unseen by the integrator until the engine, two C controls, timing protocol and decision below are committed. Keep all eight and report every unsupported input or error. The panel is small. It reflects one contributor's choices within an intentionally narrow language. There is no inference here about the distribution of real programs.

## Five commands

Time each process from the request to launch to the return of both output streams after exit. Check successful exit, empty diagnostics and the exact expected integer tuple including a final newline. Count opening an input file, translating it, evaluating the seed, executing all ticks and formatting whenever those actions are part of the command.

1. CPython 3.15 ordinary, using the [earlier launcher](../control.py) to compile the trusted source as bytes and run one call to `step` per tick.
2. CPython 3.15 specialist, using the same launcher and the independent `control` implementation.
3. The StepRun native compiler, which receives the same rule file and has no program cache.
4. Checked C, with the exact rule translated and compiled ahead of time using [an independent translator](ccontrol.py), the installed system C compiler, `-std=c11 -O3 -DCHECKED` and the seed and count at runtime.
5. Unchecked C, using the same translator, compiler and flags except for `-DCHECKED`. Run the checked C program on each input before timing a group. Use the unchecked version only on those validated study inputs.

C gets a substantial advantage in the installed comparison. Each rule is already part of its own executable. Measure translation and both builds separately once per file per pass. Show the additional cost of charging one translation and one build to a single job on a new file. This models a new rule, conditional on having the generic tools. It is a sum of recorded phases. The C toolchain and the generic StepRun command do not have to be produced again for each program. Installing or building these tools is outside all timed runs. Filesystem pages and system libraries can be warm.

## Sample and decision

For A to E use 8 and 1,000,000 ticks. For E also use 10,000,000. Add the file's zero-based numeric index across A to E to 20,971,403 on the first pass and 62,359,703 on the second. Use three shuffled blocks of all five methods per job. Reverse both the order of jobs and the sequence of commands on the second pass. Retain all positive nanosecond durations, checks and build costs. The final comparison uses the median of each method on each job, then sums across programs before taking ratios. Report passes separately and count programs winning on both. Include the worst individual loss.

**Primary comparison** — On the eight previously unseen programs at a million ticks, take the better of the two Python medians for each job. A gain requires the sum of these medians divided by the total for StepRun to exceed 1.10 on both passes. A broad tenfold result requires a ratio over 10 on both passes and at least five of eight individual ratios over 10 on both. Give the same comparison for installed C, both with and without the build charge. Never pool those comparisons into one claim. Call out any reversal on short jobs and on long jobs.

These are trusted synthetic experiments on a single machine. Arithmetic is restricted to signed 64-bit integers, including intermediate operations. A result concerns a command and a language subset. It cannot prove that arbitrary programs run faster or that compiling a loop beats a better algorithm.
