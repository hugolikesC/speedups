# Ranges specified by a start and a length

In 0.42 a loop could qualify with `range(first, stop)` and lose the shortcut with `range(first, first + count)`. The 0.43 planner can handle the second form. It found a shortcut on all 24 purpose-built examples at size 200,000. **The main solutions in the earlier varied test still received zero shortcuts.**

[Short account](SUMMARY.md) · [Plan](PLAN.md) · [Questions](ASSIGNMENTS.md) · [Sample programs](applications) · [Tables and large answers](TABLES.md) · [Use it in Python](../../../../docs/loops.md#a-starting-position-and-a-length)

## The clue in the earlier test

Each of the [24 varied programs](../plain-sums/transfer/applications) came with a small checking function. We first asked what the engine would do with both functions [after the original comparison](../plain-sums/transfer/REPRESENTATION.md). The main solutions often already knew a formula. Programmers used a loop for several of the checkers, including all four that motivated the earlier study of large coordinates or higher powers.

| Program | 0.42 on the checker | 0.43 on the checker | Why the main solution needs no equivalent loop |
| --- | --- | --- | --- |
| [D · Image buffers](../plain-sums/transfer/applications/D/workload.py) | original | powers | Difference of sums of squares |
| [AE · Cubed deviations](../plain-sums/transfer/applications/AE/workload.py) | original | powers | Difference of two squared triangular numbers |
| [BP · Lineups](../plain-sums/transfer/applications/BP/workload.py) | original | powers | Two binomial coefficients |
| [BY · Layer thicknesses](../plain-sums/transfer/applications/BY/workload.py) | original | rounded | Difference of sums of squares |
| [CJ · Grid addresses](../plain-sums/transfer/applications/CJ/workload.py) | original | powers | Product of two arithmetic sums |

At sizes 1,000 and 100,000 on both seeds, the number of checkers with a shortcut rose from two to seven. We compared the new answers with both the checker and the main solution. The other two accepted checkers kept their earlier methods. All 24 main solutions still ran as supplied. This is development evidence. None of these programs enters the timed comparison below.

## What makes a stop eligible

The [planner](../../../../speedups/_loop_plan.py) accepts one addition or subtraction in the stop, with the same start appearing on the correct side. It can read `start + span`, `span + start` or `start - span`. The start and span must themselves be simple inputs or integer literals. It checks identity by the input slot or literal, independent of any coincidence of values on this call. The start need not be zero. Two rectangular axes can use the rule separately.

For example, `range(10, 10 + 12, 3)` gives 10, 13, 16 and 19. With a negative step, `range(10, 10 - 12, -3)` gives 10, 7, 4 and 1. Reversing only the sign of the step leaves an empty range. The visited positions are determined by the built-in range. The new rule only computes a missing endpoint, checking exact integer arguments and rejecting a computed endpoint outside ±10¹⁵.

For a nonzero integer step, the length is at most the distance between the endpoints, here the absolute span. Thus the [short-call test](../small-calls/RESULTS.md) still bounds the length using only arguments, defaults and constants. No new expression is evaluated in that early test. A declined request calls the original function. That matters when a step is zero or when an empty outer range prevents the invalid inner step from ever being used.

## Timing results

We [fixed six source hashes and all 24 assignments](https://github.com/hugolikesC/speedups/tree/23ff087662c331643aa8efd9787ff60318f8a0c5/benchmarks/accelerator/ordinary-loops/range-lengths) before collecting the [implementations](https://github.com/hugolikesC/speedups/tree/b1e5013068d811856e972b864ee48e4e91b6801e/benchmarks/accelerator/ordinary-loops/range-lengths/applications). AI contributors supplied both an ordinary loop and a separate direct calculation for each question. They were explicitly asked for the new spelling of the stop. This measures what it buys if present. It cannot establish how often it occurs.

The first 16 programs visit a line. The next eight visit rectangles with the integer square root of the nominal size as the row count and enough columns to cover the size. The [audit](audit.py) independently counts the visits in the submitted source across 864 input combinations. At size eight both versions ran every ordinary loop. At 200,000 and 10¹² + 17 the earlier wrapper chose the original function in all 24. The new version chose `powers` in 13, `rounded` in eight and `grid` in three.

| Timed work | Size | Plain / 0.43 | 0.42 / 0.43 | Specialist / 0.43 |
| --- | ---: | ---: | ---: | ---: |
| Imports ready | 8 | 0.0063–0.0073× | 0.728–0.744× | 0.0045–0.0065× |
| Imports ready | 200,000 | 49.52–54.72× | 49.75–54.93× | 0.0040–0.0045× |
| Empty bytecode, launch to exit | 200,000 | 0.9985–1.0252× | 1.114–1.156× | 0.880–0.884× |
| Prepared bytecode, launch to exit | 200,000 | 1.192–1.241× | 1.259–1.317× | 0.919–0.940× |

Each cell reports the lowest and highest aggregate across four passes. A ratio above one favours the new engine. Each comparison keeps all 24 programs. The shortest in-memory job size is a regression against 0.42. Checking whether the new range qualifies can now proceed further before the visit count rules it out. The new engine averaged 117–161 µs per job at that size. The earlier wrapper took 87–117 µs. The plain call took 0.85–1.01 µs and beat the new engine every time by job median.

With imports ready at 200,000, the plain loops averaged 14.36–17.19 ms and the new engine 266–320 µs. Every loop benefited at this boundary. Even the lowest individual plain / new ratio was 20.47×. A specialist written for each problem took a further step, returning in 1.07–1.44 µs on average without general analysis.

In a fresh process with prepared bytecode, the wrapper averaged 50.84–52.04 ms. Plain loops averaged 60.60–63.57 ms. The engine won 93 of 96 paired job comparisons. With empty bytecode, the corresponding means were 111.81–114.65 ms and 112.55–117.54 ms. Here the wrapper won 53 of 96. It passed the 10% rule against 0.42 at both launch boundaries, and only with prepared bytecode against plain Python. The specialist won overall at every boundary.

At 10¹² + 17 the new engine averaged **258–277 µs** after imports. The specialist averaged 1.07–1.17 µs. The worst individual engine median was 520 µs for the [two-axis squared charge](applications/CR/workload.py). We timed neither the ordinary loop nor 0.42 at this size. The [large answers](TABLES.md#choices-and-exact-large-answers) are included for each question and seed.

## What was timed

All results are from one Apple Silicon Mac with CPython 3.13.18 and 3.15.3. In a running interpreter we timed a single call after imports. Each wrapper measurement starts with a new `Accelerator` and ends at the first answer. The other two methods call the ordinary loop or its specialist directly. Every launch uses the same application module within a job, including the direct formula. Fresh processes pay for creation, imports, input decoding, answer output and exit. Bytecode is either absent or prepared with other inputs. System file pages may be cached. Installation, making and encoding the input, preparing bytecode and checking answers are excluded.

The [raw records](measurements) hold 2,304 ordinary-size calls, 576 large calls and 2,304 fresh launches. Three shuffled blocks produce one median per method and job. The second pass uses different argument seeds and reverses the job and method sequences. A gain requires the ratio of sums of medians to exceed 1.10 before rounding in both passes at the same size, interpreter and timing boundary. The [full tables](TABLES.md) retain all comparisons and individual losses.

## Reproduce and check

The [source checks](check_length.py) compare 768 new cases across eight sizes and four seeds. They also revisit 4,732 earlier cases and 418 large answers. Two earlier calls to the [same span function](../power-sums/cases/BO/cases.py) moved from the original loop to a shortcut, one to `powers` and one to `rounded`. The third call binds the count twice and still raises the original error. All previously accelerated cases retained their method. The [unit tests](../../../../tests/test_loop_length.py) exercise steps, threshold edges, independent and dependent ranges, argument binding, shadowed built-ins and the numerical limits. The checks ran on CPython 3.10 through 3.15.

Run from this directory in a trusted checkout. The first command replays the recorded answers and rebuilds the tables without timing the work. The optional loop uses a new directory. The [0.42 planner](../release042) shares unchanged modules with 0.43. The [driver](measure.py) takes a method decision before permitting a call on a trillion-scale input.

```sh
python3.13 -IBS -bb audit.py verify
out=$(mktemp -d)
for turn in 1 2
do
    python3.13 -IBS -bb measure.py --turn "$turn" --dest "$out"
    python3.15 -IBS -bb measure.py --turn "$turn" --dest "$out"
done
```
