# A range given by a starting position and a length

A programmer often knows the beginning of a run and how many positions to visit. The previous reader accepts `range(start, stop)`. A common way to write the same run, `range(start, start + count)`, can make it decline. Is it useful to support that expression without allowing arbitrary calculations in bounds?

## Why try this

We inspected the [previous comparison of 24 solutions and their checkers](../plain-sums/transfer/REPRESENTATION.md) after the timings were complete. All four deliberately polynomial questions used a direct formula in the main solution. Their example checkers used this spelling of the stop. A prototype found five extra choices including one more sum of squares. The earlier main solutions still had no shortcut. Those examples motivated the change. Keep them visible as development examples. They do not count as new confirmation.

## New inputs

Fix the [candidate source hashes](candidate.sha256) and [24 assignments](ASSIGNMENTS.md) before commissioning implementations. Use 16 lines and eight rectangles with ascending, descending and mixed steps. Each contributor writes an ordinary loop and a calculation specific to the application. The parameters include a starting position and a span on each axis. A span is the visit count multiplied by the absolute stride. Signs of the coordinates are unrestricted.

Keep every new question, including a failure to use the method. Require exact integer answers on small and medium jobs. The independent specialist is the reference at 10¹² + 17. Use two argument seeds in the recorded comparison. Check the earlier ordinary examples for unexpected changes of answer or method. Test invalid argument types, missing or shadowed built-ins, empty ranges, step zero, unrelated names in bounds and input limits separately.

## First answer

Compare a plain loop, the 0.42 wrapper, the candidate wrapper and the specialist after imports at sizes 8 and 200,000. Give each wrapper a new `Accelerator` and time it from construction through its first returned answer. At 10¹² + 17, run only the specialist and confirmed shortcuts. Retain any decline in the counts. Never launch an unbounded direct loop to time it. Report actual giant answers and durations without inferring a speed ratio to an unobserved time.

At size 200,000 start fresh processes for all four methods. Compare an empty bytecode directory with one prepared on other arguments. Include launch, imports, reading encoded arguments, the result, output and exit. Exclude input generation, encoding, installation, bytecode preparation and verification. System file pages may be cached. Use the same source module for all methods within a job.

Measure CPython 3.13 and 3.15 on one Apple Silicon Mac. Shuffle jobs and take three shuffled blocks of the methods per job. Reverse both orders in the second pass while changing the argument seed. Use the median per job and method. Within an interpreter, boundary and size, a gain requires the ratio of summed control medians to summed candidate medians to exceed 1.10 before rounding on both passes. Report absolute time, total ratios, counts and worst losses. A designed sample of this spelling cannot establish a gain for an arbitrary program.
