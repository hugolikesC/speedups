# Repeated updates in a single call

An application starts with a list of counters. Each step replaces all the counters simultaneously. The same short sequence of steps repeats for a known number of ticks. A renderer might carry positions and offsets, a production line might track totals by stage, and a report might need an accumulated quantity from each earlier state. When only the final state matters, how much of that history does the program actually have to visit?

[What changed](SUMMARY.md) · [Both passes](RESULTS.md) · [6,240 fresh launches](LAUNCH.md) · [Public interface](../../../docs/periodic.md)

The selected method beat all 24 reserved literal loops at 4,096 and 200,000 updates and lost all 24 at twelve updates on both interpreters. These are first calls after import, with generated data already loaded. [Run the checks](audit.py) to reproduce the summaries.

[Reference methods](model.py) · [Correctness tests](check.py) · [Selection](screen.py) · [Confirmation](confirm.py)

## Exact scope

A state has one to 16 signed integer fields. Each step gives a matrix and a constant vector. One new field is a dot product of the old fields with its coefficients, plus one constant. Every row uses the same old state. There are one to 16 steps in a repeating schedule. Ticks count individual steps, including any incomplete period. The solver must return the whole final state, even for zero ticks.

Input values, constants and coefficients have magnitude at most 1,000,000. The tick count is between zero and 10¹⁵. This experiment uses bounded growth. Intermediate integers in the composed transformations stay within 4,096 bits for the required horizon. These research programs assume valid inputs. Unbounded growth can require an impractically large answer. The method also assumes the absence of rounding, data-dependent branches, intermediate output and nonlinear saturation.

## Why a jump can be exact

Write a constant 1 as an extra coordinate. Each step becomes multiplication by a matrix that preserves this coordinate. Combine steps in order to form the effect of one whole period. Applying the same transformation twice is squaring that matrix. The binary expansion of the number of periods determines which powers apply to the initial state. Finish by running the remaining steps from the beginning of the schedule. The order within a period matters. A reset followed by an increment is different from an increment followed by a reset.

This is standard matrix powering. The experiment asks whether a general implementation can pay for setup, exploit simple structure, and compete with code written for one process. It does not claim an improvement to all simulation algorithms.

## Selection and comparison

Use 24 open synthetic applications, 24 independent general solvers and one specialist for each familiar application. The tests also include dense random steps, signed values, cancellations, noncommuting operations, resets, zero ticks and many incomplete periods. Cross-check the ordinary simulator against exact powers and verify every solver before choosing a finalist.

For selection use CPython 3.13. The [screen](screen.py) uses one seed per familiar application, changing only the horizon across 12, 4,096, 200,000 and 10¹⁵ individual ticks. Run three shuffled blocks of 24 candidates per job. Rank by sum of the 96 per-job medians, then name. Fix the first and second places before opening the next set. The reserved set consists of 24 more applications made under the same constraints. Its file fingerprints will be recorded before reading their contents.

Use new seeds on familiar programs and run the reserved ones separately. Compare the following methods.

* A is the fixed winner of the development screen.
* B is its runner-up.
* M is the dense general matrix implementation with a growth check.
* D is each author's literal update loop. It runs only through 200,000 ticks.
* X is the specialist on familiar applications only.

Measure one call including construction of all powers, from preloaded tuple inputs to the returned tuple. The functions and data have been loaded, the state has been generated and its shape checked, and a separate reference has been calculated outside the timed interval. Verify the type and exact value of each result afterward. No previous output or cached schedule is supplied. These timings exclude imports and program launch.

Collect seven shuffled blocks per job on CPython 3.13 and reverse the complete order on CPython 3.15. Use all 11,424 calls. Report the ratio of sums of job medians, all wins and individual losses for each rival. Require at least 2× over M for each reserved horizon on each pass and no reserved loss against M larger than 10% for a general twofold result in this study. Test D separately by horizon using the same conditions where D actually runs. Keep the comparison with B and X. Do not extrapolate a speed ratio for 10¹⁵ ticks against D.

## Reproduction

The benchmark scripts require a trusted local checkout with the full candidate sets and manifest. The following commands run in this directory. Output paths must be new.

```sh
out=$(mktemp -d)
python3.13 -IBS -bb check.py --extra
python3.13 -IBS -bb screen.py "$out/screen.jsonl" --measure
python3.15 -IBS -bb screen.py measurements/screen.jsonl --inputs
python3.13 -IBS -bb check.py --extra --folder new
python3.13 -IBS -bb confirm.py 1 "$out/one.jsonl"
python3.15 -IBS -bb confirm.py 2 "$out/two.jsonl"
```

The two confirmation calls use the original ranking for reproducibility. Local rankings can differ. The earlier selection used 6,912 calls in addition to the confirmation comparison.

The [fixed selection](CHOICES.md) was published before the [sealed manifest](https://github.com/hugolikesC/speedups/blob/e67bf64f763aa81629a6d795f04bd6b4f539217d/benchmarks/accelerator/periodic/RESERVED.txt) was opened. A [reserved job](new) includes three files. Process the folder names in ASCII order and each folder’s README.md, check.py and workload.py in that order. Emit each lowercase file SHA-256, two spaces, the folder name, slash, filename and LF. The SHA-256 of the concatenation must agree with [RESERVED.txt](RESERVED.txt).

Run `python3 -IBS -bb audit.py verify` to check the stored timings and report. Add `--inputs` to rebuild the schedules, expected states and input fingerprints as well.
