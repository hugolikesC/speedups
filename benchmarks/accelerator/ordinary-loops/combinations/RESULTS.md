# Combining six ways to skip a loop

**Eight of 24 new programs used a shortcut at size 100,000. Across all 24, plain Python took 1.49–1.52 times as long as making a wrapper and calling it once.** The eight successes paid for the attempts on the other 16. At size 64 every function ran its original code and the wrapper added an average of 105 to 132 microseconds per job.

[Timing tables and individual decisions](TABLES.md) · [How to reproduce](METHOD.md) · [Original plan](PLAN.md) · [Question list](QUESTIONS.md) · [Short account](SUMMARY.md) · [Examples for users](../../../../docs/loops.md)

## Which result should I use?

The three collections answer different questions. All three comparisons below start in a running interpreter with imports ready. They charge for reading and checking the function on every attempt. Each collection has 24 programs. Times come from two passes on CPython 3.13.18 and two on 3.15.3 on the same Apple Silicon Mac.

| Collection | Size | Shortcuts | Plain / 0.39 | 0.38 / 0.39 | Individual wins vs plain |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Written for the six forms](applications) | 200,000 | 24 | 43.54–69.99× | 44.14–70.58× | 24 |
| [Earlier programs that suggested them](../field/applications) | 100,000 | 6 | 1.14–1.37× | 1.25–1.34× | 12–16 |
| [New questions](fresh) | 100,000 | 8 | 1.49–1.52× | 1.50–1.60× | 11–16 |

Each ratio divides sums of per-job medians. Individual wins can come from timing variation when both paths run the same code. Version 0.38 used no shortcut in any of these groups. It checks a smaller set of patterns.

The original [field comparison](../field/RESULTS.md) found zero matches in 24 programs. The six additions here were motivated by inspecting those very programs. Their second result is therefore a development result. The new questions were written separately. They include related problems as well as work with text, lists and events. Their authors could choose the implementation. Some had worked on earlier tests. Eight successes are evidence about these particular questions. The collection cannot establish a general success rate.

## What combined successfully?

| Operation | Earlier example | What the wrapper counts |
| --- | --- | --- |
| Several changing quantities | [Open bins](../field/applications/G/workload.py) | Express the current quantities as linear functions of the iteration. Multiply and add their contributions up to degree three, then apply a fixed final charge. |
| A rounded quantity with a final price | [Storage bill](../field/applications/AS/workload.py) | Sum the whole units with signed floor division, then apply the price and offset once. |
| Two repeating schedules | [Matching clock readings](../field/applications/AN/workload.py) | Count where labels coincide using four rounded sums, even if the joint cycle outlasts the observation. |
| A charge for changing state | [Rail changes](../field/applications/BP/workload.py) | Compare the labels of both ends of each link before skipping repeated movements. |
| Consecutive decimal identifiers | [Stamp revenue](../field/applications/CI/workload.py) | Subtract two cumulative digit totals. A printed zero contributes one zero digit. |
| Repeated demand with a changing cap | [Ticket sales](../field/applications/AA/workload.py) | Split at the change of limit and count full and partial repetitions on both sides. |

The [new display boards](fresh/V/workload.py) and [printing job](fresh/CO/workload.py) qualified. The [invoice printer](fresh/BH/workload.py) first builds a dictionary keyed by characters. The [water supply](fresh/CR/workload.py) slices an iterator over repeated demands. Both solve related problems in forms the reader skipped. The library has to recognise the entire calculation, including the order of updates. An unsupported implementation still runs.

For the eight accepted new programs the plain functions took 24.26–43.11 times as long in memory. For the 16 declines the ratio was 0.95–1.00. At 64 the plain functions averaged about six microseconds. The overhead of inspecting them overwhelmed any benefit. At eight positions the plain targeted functions won all 96 individual in-memory comparisons. Avoid building the wrapper for a single short call.

## What survives a fresh launch?

Only the targeted collection was measured from process launch. The interpreter, imports, input, calculation, output and exit all count. At 200,000 positions, starting with an empty bytecode directory gave plain-to-new ratios of **1.076–1.122×**. CPython 3.13 met the 1.10× rule in both passes. CPython 3.15 missed it. With bytecode prepared on other inputs both versions met the rule at **1.3505–1.3809×**. At eight positions the wrapper lost in aggregate in all launch settings.

## A large result with a narrow meaning

The [schedule derivation](schedules/DERIVATION.md) replaces a pass through the intervals of a cycle with four sums. On **long cycles near the earlier prototype’s 200,000-change limit**, that prototype took **2,214–2,898× as long** as the new arithmetic. Across 24 jobs the sums of medians went from 613–682 ms to 0.235–0.283 ms. Both methods already skip repeated cycles. On short cycles the prototype won, taking just 0.39–0.47 times as long. Those [times](schedules/TABLES.md) compare two internal calculations without source analysis, validation of a user function or interpreter launch.

For a separate set of supplied examples over 100 billion positions, the median per-function first call with analysis took 331–354 microseconds across passes. The slowest individual median was 3.55 ms. No enormous plain loop was timed. There is no measured end-to-end ratio for those examples.

The [application checks](check_series.py) compare 1,080 small cases with ordinary and independent answers. They also compare 240 enormous cases against separate problem-specific code and a second arithmetic calculation. The [schedule checks](schedules/check_clocks.py) include 370 supplied answers, 24,000 small random cases and 400 large comparisons. These checks and the 1,005 compatibility cases test many boundaries. They leave room for undiscovered mistakes.
