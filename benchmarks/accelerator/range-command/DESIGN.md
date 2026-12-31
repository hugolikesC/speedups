# First answer for a nested loop with dependent limits

A nested sum can describe the total area of stepped panels or the cost of all valid choices of three offsets. [The Python package](../../../docs/range-sums.md) can already evaluate such sums by eliminating loops symbolically. Its [process comparison](../range-sums/LAUNCH.md) showed a substantial gain around 2.5 million terms and an overall loss around 25,000. This experiment asks whether lowering the startup cost changes that threshold. It also tests whether the approach works on previously unseen sums where a limit depends on two different earlier indices.

## Inputs

Read a restricted sum expression as an argument and an object of integer parameters from JSON. Each range starts at zero. A stop combines a nonnegative offset up to 10¹⁵ with a sum of earlier indices, each multiplied by an integer from zero through eight. Use one through five loops. The summand is an integer polynomial written with addition, subtraction and multiplication. Degree plus loop count must be at most ten. The [reader](schema/parse.go) takes ordinary decimal literals, ASCII identifiers and ordinary spaces. No source text is executed.

## Selection before opening the new applications

Use twelve exact algorithms. [The checks](schema/parse_test.go) include rejected source and parameter inputs. Verify each method against independent small loops and large totals. Check that the command and the Python package agree on the bounds and the expression tree for every timed problem. Run additional boundary tests before the final command measurement. If a defect is found, repair it and rerun the affected tests before timing.

Use the 24 published [loop programs](../range-sums/loop) as the development group. With seeds 692171 through 692194, use the four scales from [the earlier comparison](../range-sums/launch.py). For each of these 96 problems, time five shuffled blocks of the twelve algorithms. Each receives the parsed expression and bounds in memory. Require exact answers. Select the two lowest sums of job medians, breaking ties by name. The command uses the first. The second is a general native control. Record the decision and the fingerprint of the 24 new programs before opening them.

## Process comparison

Use new seeds 341053 through 341076 on the familiar set. Use 581047 through 581070 on the reserved set. The reserved formulas use three or four loops and at least one limit which adds two earlier indices. Within each group use all four scales. Short uses an outer stop of four. Middle and large use the first outer stops reaching 25,000 and 2,500,000 terms, respectively. Trillion uses an outer stop of 10¹². Count terms with a symbolic sum of one. Omit the literal loop at a trillion. Do not extrapolate its time.

* A and B are the first and second Go solvers, including the same input checks.
* P uses the portable [0.26.0 wheel](https://github.com/hugolikesC/speedups/releases/tag/v0.26.0) with the same expression and parameters in a fresh interpreter.
* D is a literal loop in Python written for each formula. It only needs the parameters.
* X is an independently written Go shortcut for each familiar formula. It also only needs the parameters.

For the 96 reserved jobs compare A, B, P and D where feasible. On the 96 familiar jobs also include X. Use five randomized blocks per job. Switch Python from 3.13 to 3.15 for pass two and reverse both the job order and command order. Each pass measures 4,080 fresh processes and checks the complete integer output. Start the clock immediately before launching each command and stop it after capturing its output and exit. Exclude installing software, compiling binaries, generating inputs, writing data files and checking results. Permit operating system caching. Use one Apple Silicon Mac and report language differences.

Report each group and scale separately. Divide each rival’s sum of job medians by A’s. A consistent win requires a ratio of at least two on both passes and no job where A takes more than 110% of that rival’s time. Give all losses and the smallest relative gain even if the aggregate target succeeds. The change from Python to Go includes the cost of changing runtime.
