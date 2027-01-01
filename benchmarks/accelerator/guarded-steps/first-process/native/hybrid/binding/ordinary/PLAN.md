# An ordinary range loop on its first call

[StepFast](../../README.md) normally expects two state-update definitions. Here the application supplies a trusted Python file with its original function. Read the bytes, parse the function using CPython, run initial integer arithmetic, translate the loop into a checked rule, compute its endpoint and return the original integer or tuple. Keep these costs inside the first answer. No manual conversion, answer cache or application-specific library build.

## Freeze and test

A separate AI contributor prepared 12 synthetic tasks with one ordinary `for i in range(n)`, plain scalar integer state and arithmetic, and an independent Python solution. This is a test within the target language. General Python applications can use features outside this language. Freeze the candidate, its tests, schedule and this plan before the integrator inspects the files. Keep every file in the test, including any failures. Do not repair the inputs. Stop on a wrong answer. Disclose any rejection.

Use 8 and 1,000,000 iterations for every file. Use 16,480,271 and 75,024,371 plus the zero-based program index for the two passes. Run three shuffled blocks of four methods in a separate CPython 3.15 process for every observation. Shuffle the cases. Reverse both orders for the second pass. The parallel checks and build preparation stay outside all clocks. Recheck types and answers against ordinary CPython and the independently written control.

- **Plain** runs the original function with the arguments ready. **Expert** runs the independent alternative from the same file. Take the faster of the two medians for each job and clock for the strongest Python comparison.
- **Source** starts with the translator as plain Python source, with an installed native library and extension. **Installed** uses the same files with pre-generated checked hash bytecode for the generic translator only. Both load the supplied function for the first time from its source bytes. Both use `-IBS -bb`. No new bytecode is written in any observation.
- Time the entire process from the parent through exit. In the child also time the first answer after the input bytes are in memory, including imports of the translator and native extension. Keep an extra split after those imports and before parsing the supplied file. On the two plain Python paths the inner clock begins with the callable ready. Report the clocks separately. Installed programs and OS file caches may be warm.

## Decisions

For one million iterations the primary comparison is the source translation command against plain Python. Seek at least a twofold gain in aggregate on both passes, with at least nine of twelve programs faster on both. Separately compare against the faster Python method. A broad tenfold result requires the aggregate and at least eight programs to exceed ten on both passes, on the same clock against that stronger control. Show losses, installation effects, the eight-iteration case and the exact division of work. Aggregate ratios divide the sums of per-job medians. Timing does not cover acquiring the tool or compiling the toolchain.
