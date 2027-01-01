# Can we read a single count cheaply?

The [earlier preflight](../small-spans/RESULTS.md) looked for two endpoints or a starting position and a span. It helped on distant coordinates. It failed the test for wider use. Of 192 programs at size eight, [31 or 32](../small-spans/MISSES.md) still reached the planner with one range taking a single name. Their aggregate time made up roughly 65% of 0.43's total across the small jobs.

Try handling only an ordinary loop over `range(n)`. Leave the released small-call check first. On a miss, compare the prefix through the first loop with three local templates. One initialises a total. The others also copy an argument to a local, before or after initialising that total. Accept exactly one loop and one unmodified positional count of exact type `int` at most 384. This check can only return control to ordinary Python. It cannot approve an arithmetic shortcut.

We saw the 192 development functions in the previous study and checked the potential coverage of the [new recogniser](count.py) on the previous two seeds. Freeze it before measuring its costs. Build separate private copies of 0.43 with and without this addition. Hold every other module constant. Do not change the installed software.

## In a running interpreter

Compare direct Python, a fresh 0.43 engine, and a fresh trial engine. Start before construction with modules available. Stop at the first answer. Keep all analysis and fallback costs. Exclude generating inputs and checking answers. At nominal sizes 8 and 4,096 report each panel separately, then all 384 cases. Each group contributes all 24 main functions.

1. **Development, 192.** Repeat the eight groups from the [wider check](../small-spans/WIDER.md).
2. **Additional, 120.** Use the original applications, transfer, further, broader and power-sum groups. These public programs were not used to select the three prefix forms. This is a retrospective comparison, not a blind sample.
3. **Other shapes, 72.** Keep the relative ranges, near endpoints and distant endpoints from the previous study. Near and distant use different arguments with the same code.

Use width 4 at size 8 and 17 at size 4,096 for the original, transfer, further and expressions generators that require a third argument. The sizes describe generator inputs, not identical numbers of visits or costs. Keep every unsupported function. Use argument seeds 45,751,399 and 92,820,307 plus the index within the group.

## From process launch through exit

Use the **31** single-count misses identified by the [first Python 3.13 pass](../small-spans/measurements/wider-313-1.jsonl) at size eight. This deliberately concentrated panel is for measuring setup costs where the new test might help. Keep all 31, even if the new test does nothing. Time each method at both sizes and with both empty and prepared bytecode directories. Include interpreter launch, all imports, input reading, the answer, output and process exit. Exclude preparing other-input bytecode, encoding, installation and validation. Allow file pages to be cached. Timed children may not write bytecode.

## How to decide

Use Python 3.13 and 3.15 on this Mac, two passes per version, nine shuffled three-method blocks per in-memory job and three blocks per launch job. Reverse the job order and each method sequence on pass two. Use the median of a method's observations for each program and the ratio of sums of medians over each panel. A ratio above one favours the trial. Show the fastest simple alternative, losses and absolute costs alongside gains.

A gain over a control needs a ratio above 1.10 on all four passes. To consider a new default, require a gain over 0.43 on both the development and additional panels at size eight, and no pass above 110% of 0.43's elapsed time for any panel, size or boundary. Test comparisons before rounding. A failure on either panel rules out general adoption on these data.

Reject the candidate on any changed answer, input mutation, hidden exception, double execution, or new early return where 0.43 selects arithmetic. Repeat the earlier 4,732 cases and 418 giant controls. Test the three prefix forms, reassigned parameters, nested loops, huge defaults, keyword calls and cutoff neighbours on CPython 3.10 through 3.15. Keep the result a separate experiment pending review.
