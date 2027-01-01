# Can we decline small loops before reading their source?

At size eight, [0.43](../range-lengths/RESULTS.md) often needed more than 100 microseconds to decide to run roughly one microsecond of Python. The original small-call check bounds the distance between **any** two integers in the call. One distant coordinate or a large weight can defeat that test. A pair of addresses ten billion and ten billion plus eight is still only eight places apart.

This [prototype](early.py) asks a narrower question. Can we read just the arguments to `range` on ordinary CPython builds and choose the **original** function sooner? Only 0.43 can authorise a shortcut. No change to the installed package is part of this study.

## Fixed comparison

Freeze the code and timing script before recording. Use the [24 programs with relative stops](../range-lengths/applications) and [24 with explicit endpoints](../plain-sums/applications). Run the second group twice, near zero and translated by 10¹⁰. These are development workloads. We have seen the functions, checked coverage and used missed examples to refine the reader. New input seeds are a repeat on these functions, not independent evidence of general coverage.

- Compare a direct call, a new 0.43 `Accelerator` and the same new object with the extra check. Include object construction, analysis and the answer. In the imported process keep modules loaded and no saved plan. Compare nominal sizes 8, 384, 385 and 200,000. Round rectangles up to a whole number of rows. Count what the code actually visits.
- For **all 24 relative-stop programs** at 8 and 200,000, also measure fresh interpreters from launch to exit, with both an empty bytecode directory and bytecode prepared on other inputs. Include imports, reading arguments, writing the answer and process exit. Use the same workload and library paths. No child may write bytecode during measurement. Disk pages may already be resident. Exclude generating inputs, installation, priming and checking the results.
- Use CPython 3.13 and 3.15 on this one Apple Silicon Mac. Give every method three observations in shuffled blocks. Reverse the jobs and method order with a new argument seed for the second pass. Retain every function and every miss. For each condition take a median per method per program, then divide the sum of control medians by the sum of trial medians. A value above one favours the trial.
- Call a result a gain over a named control only if the ratio exceeds 1.10 on **all four passes** for that condition. Flag a regression if any pass falls below 1/1.10. Report absolute costs, direct Python, win counts and outliers. A gain over 0.43 alone says nothing about beating a direct call.

## Rejection tests

Any wrong answer, hidden exception, double call or early decision on a case where 0.43 can skip the loop rejects the prototype. Compare the decisions to independently counted visits on these 48 functions. Exercise step signs, zero steps, empty inner ranges and argument shadowing. Check the 4,732 earlier cases and 418 large witnesses. Do not execute a giant original loop as a test. Restrict any conclusion to tested implementations and inputs.

Use the [0.43 source](https://github.com/hugolikesC/speedups/tree/03c6b5c74908ee2de1afade34fbdb9c73551895d) for the baseline. Any later production proposal needs a separate review of the interpreter dependencies, the cost of large misses, calls that were already cheap, and evidence beyond the design programs.

## Recording correction

The first attempt started in a reduced checkout. A full-checkout smoke test showed that a same-named helper from another study could supply the list of files to hash. We stopped the incomplete pass without examining any timing values, pinned the helper by path and restarted from the beginning. The [original precommitment](https://github.com/hugolikesC/speedups/commit/555206a6a16728af8bd8663599765dfb5c68fcc0) preserves the same candidate, comparisons, input seeds, order and decision rule.
