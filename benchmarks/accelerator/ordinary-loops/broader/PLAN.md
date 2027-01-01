# How often does the wrapper help on other work?

The main [ordinary-loop experiment](../PLAN.md) used problems chosen for a specific language of arithmetic. Test the same wrapper on a broader mix before claiming useful general coverage. This is a deliberately varied collection of examples. It cannot represent the prevalence of particular functions in users’ programs.

## Inputs and caveats

Twenty-four independent [functions](applications) cover readings, text, bookings, inventory, ranks, grid choices, schedules, simple state transitions and other tasks. Authors could use ordinary Python built-ins and imports. They were free to choose the style and did not have to write a particular loop. Each included a separate small-input calculation. These tasks were selected by the project, not sampled from a software registry. The developers saw the original function bodies and probed for likely eligibility before this timing protocol. Treat the results as a diagnostic.

Each [specialist](specialists) was written by a different contributor than its corresponding baseline, who could read the baseline and problem but received no timings. Include full first-call work, no training or reuse. Check compatibility on multiple lengths and seeds. Exclude any incorrect specialist from claims about that control. Keep the original and wrapper columns on every job. Do not replace losing functions.

## Measurement

- Record the actual path for a new seed on each of two passes. Use sizes 64 and 100,000. Charge ordinary execution, analysing and calling the unmodified function, and a separate specialist. Generate inputs outside the clock. Include fallback time, including analysis of unsupported code. Report coverage by exact shortcut and individual case.
- Run three shuffled timing blocks per job on one Python version, then three with reversed order on the other. Include setup in a running interpreter with modules available. Separately launch a fresh process on every measurement with normal prepared bytecode. Use identical argument JSON for all methods. Load each supplied module in full including top-level imports. Only the wrapper run imports the extra library. Capture the exact result, including its type, and process exit. The operating system can keep files in memory.
- Compare summed per-input medians and the median of individual ratios. Show individual wins and losses. Keep small inputs separate. Use a 10% margin in both passes to call a win or slowdown on a job. Report the generic wrapper against the ordinary baseline and the tailored method separately, without multiplying ratios. Do not select a winner on the timed answers and present it as a deployable system.
- A faster result from a hand-written method is an opportunity for further work. It does not show that an automatic selection method can achieve that gain on a new function.
