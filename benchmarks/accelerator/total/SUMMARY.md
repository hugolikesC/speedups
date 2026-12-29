# When does a first call pay for its own lookup table?

A shop measures two rolls at 1,000,000 and 1,009,999 micrometres. Both sell as 100 cm. The [label printer](../stages/entries/D/application.py) can format `100 cm / 3 ft 3 1/4 in` once and print it twice. How much can a program save by spotting repeats in its first batch?

[AU](entries/AU/candidate.py) looks for duplicates twice. It can skip converting the same measurement again, then share a label across different measurements. Above 64 values, it checks the start and samples at regular intervals. At 2,048 rows it samples positions 0 through 44 and positive multiples of 45. If they all differ, AU skips the full dictionary. Otherwise it counts distinct keys and keeps the table only if grouping saves at least a quarter of the calls at that stage. It restores every output in order and keeps nothing for the next batch.

## How the comparison worked

The [plan](PLAN.md) made Cache the primary comparison. All 99 Python entries passed review and probes. The [development screen](DEVELOPMENT.md) used 27 applications and 324 jobs per interpreter. AU led on combined time. The top five advanced. Another 72 applications with three fresh seeds gave 2,592 confirmation jobs per interpreter, split evenly across four patterns and lengths of 16, 256 and 2,048. Across both phases, including controls, 113,400 calls produced 87,696,000 output values. Every answer matched.

We timed each method's first call per job, including local imports, sampling, tables and output. Interpreter launch, loading the application and preparing the input were outside it. Each call had fresh code and an input copy in a running process on one arm64 Mac. Libraries and operating system caches could already be warm.

## What the results mean

Direct runs both functions on every row. Cache wraps the second in a fresh `functools.cache`. Keys uses a dictionary to finish each distinct prepared value once. Map uses the portable 0.21.0 Python helper. The [confirmation measurements](RESULTS.md) divide each control's total time by AU's total. Above one favors AU.

| CPython | AU total | Cache | Keys | Direct | Map | Floor |
| --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | 667.21 ms | 1.20384 | 1.09526 | 2.15783 | 1.28010 | 1.01481 |
| 3.15.3 | 684.19 ms | 1.10953 | 1.09526 | 2.13355 | 1.34541 | 1.00117 |

AU beat Cache on 1,531 and 1,490 of the 2,592 jobs per build. Keys was the fastest single control on each build. AU cut that total by about 8.7% despite losing 1,330 and 1,327 individual jobs. Floor picks the fastest of the four controls for each job after seeing the times. AU beat Floor on 768 and 761 jobs. The combined savings on those wins barely outweighed the losses. AC finished slightly ahead of AU on both builds in confirmation. The study kept AU as the first pick.

The highest ratios came on Raw, where each input appeared eight times. Direct took 4.88 and 4.74 times as long. On Unique, every value differed at both stages. AU took 1.11% and 0.83% longer than Direct. On Intermediate, distinct rows shared prepared values. On Both, repeated rows also shared values across groups. Direct took over three times as long as AU on both patterns, yet Cache and Keys both finished sooner than AU.

A single timing can shift a total. Cache took 75.61 ms on 3.13 job 1196 and 19.33 ms on 3.15 job 1520. AU took 1.06 and 3.32 ms. The first pair alone accounts for more than half the 3.13 gap between Cache and AU. On [3.13 job 1923](confirm313.json), AU took 36,750 ns against 8,541 ns for Cache. We kept every observation. What caused the spikes is unknown.

## When to try it

Use this experiment only with pure functions that always succeed on these values, can run out of order and return interchangeable immutable answers. Each stage needs one exact key type from integers, strings or bytes. Samples can miss repeats. A useful next test would repeat the comparison on another machine using new applications with uneven bursts of reuse.
