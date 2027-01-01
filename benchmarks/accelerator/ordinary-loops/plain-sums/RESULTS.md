# What a distant coordinate costs on the first call

Moving both ends of the same range by ten billion changed which calculation could do the work. The two versions agreed on that choice. Version 0.42 could make it earlier. At size 200,000, on the 24 distant jobs, the first call with imports ready took **1.28× to 1.34× as long in 0.41**. The difference fell below 4% for a fresh process with prepared Python bytecode. We found no general advantage for running every function through the wrapper.

[Study plan](PLAN.md) · [Short account](SUMMARY.md) · [Complete tables](TABLES.md) · [Repeat](REPEAT.md) · [Broader comparison](transfer/RESULTS.md) · [Use it in Python](../../../../docs/loops.md)

## Why the order matters

Consider the [storage example](applications/D/workload.py). Each shelf costs a fee plus its number times a rate. For a block starting at shelf `b`, a calculation indexed from zero uses the charge

```text
fee + rate * b + rate * x
```

Shift the block by ten billion. It still has the same length and price rule. Now the constant term exceeds a million. The general reader has a coefficient limit of a million. The [power-sum method](../power-sums/DERIVATION.md) can use the exact constant.

The [planner](../../../../speedups/_loop_plan.py) already parses the normalized expression to find its names. It keeps that syntax tree for a plain sum. A parameter of magnitude over a million, excluding the axis lengths, is a hint to try a [bounded expansion](../../../../speedups/_loop_powers.py). It confers no permission to replace a loop.

1. Require an unfiltered sum over one range or a rectangle, with the supported integer operations. Keep checks on all intermediate coefficients and degrees.
2. Account for the alternative order of every decreasing range. With two decreasing axes there can be four possible orientations.
3. For **each** orientation require a surviving monomial with total degree above three or coefficient magnitude above a million. This rules out the older polynomial reader in every orientation. Use the expansion for the original orientation.
4. If the expansion fails or any orientation stays within those limits, continue with the earlier reader and its usual checks. Large inputs can cancel. Reversing a descending range can make a constant small again.

This reasoning applies to the normalized plain sum. It does not extend the public formula language. Rounding and conditions retain their separate handling. See [tests for the boundaries](../../../../tests/test_loop_plain.py).

## Results on one Apple Silicon Mac

The [24 paired programs](applications) are purpose-built, AI-assisted examples. Sixteen have one loop and eight have two. The second input changes exactly two arguments, both endpoints of the first range, by 10¹⁰. The two halves have equal weight by construction. Near zero the 16 single ranges used `rounded` and the eight rectangles used `grid` at the larger size. All 24 distant jobs used `powers`. At size eight both versions ran the supplied function for both origins.

The table shows ranges across two passes each on CPython 3.13.18 and 3.15.3 at size 200,000. Larger ratios favour 0.42. Each cell divides sums of per-job medians within a single pass, with three shuffled samples per method. A gain in the [full tables](TABLES.md) requires both ratios to exceed 1.10 before rounding on the same interpreter.

| Timed work | Origin | Plain Python / 0.42 | 0.41 / 0.42 |
| --- | --- | ---: | ---: |
| Imports ready | Distant | 68.60–91.53× | 1.28–1.34× |
| Empty bytecode, launch to exit | Distant | 1.08–1.14× | 1.05–1.12× |
| Prepared bytecode, launch to exit | Distant | 1.34–1.41× | 1.02–1.03× |
| Imports ready | Both | 58.80–71.09× | 1.07–1.17× |
| Empty bytecode, launch to exit | Both | 1.04–1.07× | 1.02–1.05× |
| Prepared bytecode, launch to exit | Both | 1.28–1.30× | 1.01–1.02× |

Most of the difference from plain Python was already available in 0.41. The additional saving per distant job averaged 80–111 microseconds with imports ready. The earlier version sometimes won. In the first 3.13 pass it beat 0.42 on two of those 24 jobs. In the second pass, for the near jobs, the 0.41 / 0.42 ratio was 0.882 overall and just 0.303 on AY.

Starting with empty bytecode, the mean saving over 0.41 per distant job was 12.1–13.0 ms on 3.13 and 6.1–7.1 ms on 3.15. The 10% rule passed against 0.41 on 3.13 only. Against plain Python it passed on 3.15 only. On 3.13, plain Python still won four and five individual jobs. At size eight in memory the original function won every job.

A local file search overlapped part of the first 3.15 empty-bytecode series. The primary numbers include that run in full. We reran the entire first pass with identical inputs and order after the search ended. [The sensitivity table](REPEAT.md) compares the extra measurements with the originals. All 24 decisions stayed the same. For distant inputs with empty bytecode, the ratio against plain Python was 1.1192 in the original pass and 1.1147 on the repeat. Against 0.41 those ratios were 1.0542 and 1.0458.

## What the timers include

All calls to the wrapper construct a new `Accelerator` and pay through the first answer. In memory the imports are ready. A fresh process pays from launch through exit, including imports, reading and decoding arguments and printing the answer. Prepared bytecode was produced with other inputs. File pages may be cached in either launch test. Installation, input generation, encoding and answer checking are outside the timers.

For the second pass the job and method sequences are reversed and the argument seed changes. The [primary files](measurements) hold 3,456 in-memory samples and 3,456 launches. The [extra pass](repeat) adds 864 of each and stays separate. No comparison assigns a ratio to the count of mathematical terms skipped.

## Check and reproduce

The [checks](check_order.py) compare 1,152 small paired inputs, 4,732 prior cases and 418 prior large answers. All method choices agree with [0.41](../release041). In a fresh interpreter the 24 distant examples also ran without loading the four general formula modules. These checks passed on CPython 3.10 through 3.15. The [candidate checksums](candidate.sha256) were published before the separate [varied questions](transfer/PLAN.md) went to contributors.

In a trusted checkout, run from this directory. The first command verifies the saved records and also checks the broader comparison. It takes no new timing samples. The remaining commands are optional measurements in a new directory.

```sh
python3.13 -IBS -bb audit.py verify
out=$(mktemp -d)
for turn in 1 2
do
    python3.13 -IBS -bb measure.py --turn "$turn" --dest "$out"
    python3.15 -IBS -bb measure.py --turn "$turn" --dest "$out"
done
python3.15 -IBS -bb measure.py --turn 1 --dest "$out/repeat"
```

The [measurement driver](measure.py) uses separate copies of the relevant source files for fresh processes. The [0.41](../release041) and [0.42](../release042) engines share the unchanged files. Both this study and the varied questions use the saved 0.42 planner. The [audit](audit.py) regenerates the inputs, decisions, answers and expected ordering before reconstructing the tables. It checks internal consistency. The recorded durations remain observations from this machine.
