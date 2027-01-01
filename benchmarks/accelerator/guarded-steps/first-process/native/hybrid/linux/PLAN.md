# Do first-use gains survive a different operating system?

Repeat the three recorded comparisons on Debian GNU/Linux 13 for ARM64. Compare complete commands to complete commands and the first request inside a Python interpreter to the corresponding first request. In particular, measure whether a new rule on its own can still beat an already compiled C program and whether a direct Python import still helps with faster process startup.

## What is held fixed

Use the exact original Rust and Python files, [rule collection](../PLAN.md), [direct binding](../binding/PLAN.md), [ordinary loops](../binding/ordinary/PLAN.md), input order, parameters and decision thresholds. The guest uses the source tree at [6307882f](https://github.com/hugolikesC/speedups/commit/6307882f). Repeat every case. Retain all times. On a failure preserve the failing attempt, explain it and distinguish any corrected session. No extra tuning using the recorded data.

- Run `trial.py` with both `main` passes and both `long` passes. Compare StepRun, StepFast, prebuilt C and both Python solutions. Check that results and step counts agree across systems. Retain the 1.10× target over StepRun on panel F at a million ticks.
- Run the two passes of `binding/measure.py` with the matching local shared library. Check the original fivefold goal on tiny jobs and the 20% reduction on long jobs.
- Run both passes of `binding/ordinary/collect_loops.py`. Check the original double-speed and nine-win target for a million iterations. Retain the comparisons to the stronger Python control on both systems.

## What changes

This is a virtual machine using the same physical Apple Silicon chip, with two virtual CPUs, 2 GiB of RAM, a local guest filesystem and no shared host project directory. Debian supplies CPython 3.13.5 and GCC 14.2.0. Use the same Rust 1.100.1 toolchain version, matching Cargo lock files and release profiles. Each system builds its own binaries ahead of the measurement. Generic installation is excluded in both. The operating system, scheduling, filesystem, C compiler, Python interpreter and virtualization all differ. The exercise tests portability within this setup. It cannot establish either replication on independent hardware or the isolated effect of changing only the OS.

## Analysis

Use separate per-platform tables. A ratio above one favors the candidate. Retain the original main tests even where a secondary comparison gives a larger ratio. Highlight reversals in both directions. Absolute differences on the shortest tests can be more useful than large ratios. Verify each raw file against its guest checksum during transfer. Use the archived Python reference replay and compare the same program, seed, answer, work accounting and schedule on both systems.
