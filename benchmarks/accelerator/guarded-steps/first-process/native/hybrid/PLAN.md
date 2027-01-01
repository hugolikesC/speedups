# Does an exact shortcut still help after compiling the loop?

[StepRun](../RESULTS.md) uses native code but still evaluates every tick. StepFast interprets a bounded prefix of the same rule. It can prove a block of future states, detect an exact repeated state or compile the remainder. Two costs matter here. Can this reduce the elapsed time for a user with one file? Can a Python program use the shortcut on its first call, even including the cost of loading the binding?

## Development and unseen programs

Panels A through E, 44 programs in all, are development data. An initial [combined implementation](https://github.com/hugolikesC/speedups/commit/91284a6a) skipped over 99% of a million ticks on both development seeds in eleven of them. Short locally valid jumps could keep wiping out the history needed to see a longer period. Three changes address this.

- Prefer a useful stretch of proved steps over very short advances. Do not keep proving a period which just scales the last one-step displacement.
- Shorten the search after large, irregular second differences. Allow a longer search on remaining large jobs. This heuristic affects the amount of exploration only.
- For periods too long to fit six observations in the search budget, try a straight line through three observations. Require exactly the same path, arithmetic and identity proof over the whole interval.

After trying these changes on development data, seventeen of 44 programs skipped over 99% of the million ticks on both of the earlier seeds. Counts are for selection of a candidate. They do not estimate performance on new data.

Freeze the engine, protocol, programs already seen and this decision before the integrator reads panel F. A separate AI contributor prepared ten more synthetic problems and independent controls. Use all ten, report any unsupported program and stop on the first mismatch. The panel is an independent exercise in the same small rule language.

## What gets timed

Repeat an entire command for every observation. The outer time covers requesting the process, collecting the answer and diagnostic output and waiting for exit. Each command reports an exact tuple of plain integers. The four Python commands additionally report their first calculation time in nanoseconds. That second clock starts after loading the bytes into memory. There is no saved rule-specific compilation, answer table or background work for either StepFast method.

1. **Ordinary Python.** The inner clock starts with Python functions ready. Build the initial state and run the original step on every tick.
2. **Specialist Python.** Same setup, using the independently supplied solution.
3. **Fresh binding.** From the same bytes, include importing the wrapper and its dependencies, loading the native library and computing the first tuple. No parser or library is loaded at the start of the inner clock.
4. **Loaded binding.** Begin after loading the library, before submitting rule bytes to it. This still includes parsing, proof work and any compilation. The first observation of each process is its only query.
5. **StepFast command.** Launch the installed combined executable with just the path, seed and count.
6. **StepRun command.** Rebuild the previous frozen compiler with the same toolchain and path mapping as StepFast. Run the same file without trajectory discovery.
7. **Checked C** and **unchecked C** are the two installed [compiled controls](../ccontrol.py). Give these programs the advantage of having a separate executable for each file. No translation or compilation time is charged to them. Check the checked build on each input before the timed observations.

Keep outer durations for all eight methods and inner durations for the first four. Do not compare inner against outer. Independent step accounting comes from another call outside the measurements. Recheck every answer. Operating system file pages and installed runtimes may be warm. A first use of a new rule assumes that the tool itself is installed. A clean local release build of StepFast during development took about 49 seconds with dependencies downloaded. Account for installation separately.

## Decisions

Use 8 and 1,000,000 ticks on all 54 files, plus 10,000,000 on E and F. Use seeds 56,100,047 and 30,473,869 plus each file's zero-based index across the numeric ordering of panels A to F. Shuffle cases and three blocks of the eight methods per case. Reverse the whole case and observation order on pass two. Use the medians of three observations, with equal weight per job. Report the ratio of sums, individual wins, repeated wins over tenfold and the worst loss.

**Primary test** — On F at one million ticks, compare StepFast and StepRun from process launch. A gain from the combined method requires StepRun time divided by StepFast time over 1.10 on both passes. Separately report each command against the lower of the two Python medians per file and against installed C.

**First call from Python** — At that same size on F, compare the fresh binding with the better ready Python control for each job. Give loaded results separately. For either test a broad tenfold result requires the aggregate ratio to exceed ten on both passes and at least six of the ten files to do so individually on both. Keep all short-job and long-job reversals visible. A total over this group does not imply a gain on arbitrary workloads.
