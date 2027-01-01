# Can an existing Python loop run faster on the first call?

The proposed interface takes an ordinary, trusted Python function. Keep the body and the inputs unchanged. A successful shortcut must return the same integer as the original. When the transformation cannot account for the function or its inputs, call the original. Never silently discard an update, change a raised exception to a value or coerce an argument to a different type. Limit this experiment to ordinary sequential execution, with no tracing, concurrent mutation, interpreter hooks or changes to the Python built-ins.

## Target

Use one running integer total, one range or two independent ranges, elementary arithmetic and an optional condition. The function may assign simple local values. It may use non-zero offsets, non-unit steps or a descending range. Admit only operations covered by a checked exact sum. The target is opt-in and does not change the interpreter or rewrite the original file.

[The initial applications](applications) include 24 functions with independent calculations for small sizes. There are six each for changing rates, rounded quantities, paired schedules and grids. Use them to check implementation choices. A second independently written collection will exercise the same four families after the contract is set. Show results on the full second set including any functions that use the ordinary path. Keep individual losses and rejected examples in the evidence.

## Checks

- Use small direct calculations on negative steps, empty and singleton ranges, near-boundary values, signed costs and unequal dimensions. Compare the optimised, normal and independent calculations. Check large totals against the original loops separately.
- Extra compatibility cases should exercise nearly eligible programs such as an accumulator that feeds a later calculation, a local variable that can survive to the next iteration, a division that may raise and an argument that changes the result type. Check state changes on supplied containers and compare exception classes and exact return types.
- Test ordinary files, missing source, source changed after a function was loaded, a new implementation assigned to a function, rebinding of range, positional and keyword arguments, bounds and unsupported values. Verify the shipped interface on CPython 3.10 through 3.15.

## Clocks

Use 24 more functions with a new seed. For single ranges use lengths 8, 200,000 and 1,000,000. For grids use 3 × 4, 640 × 480 and 1,600 × 1,200. Measure both normal execution and the complete first application of the shortcut including analysis, guard checks and any fallback. A third measurement may show the separate cost once the function is wrapped. Count selection even if the unmodified loop wins.

Launch a new Python interpreter for every command measurement. Both commands load the same ordinary function, read the same JSON and print one answer. Only the accelerated command imports the added library. Use empty and prepared bytecode directories. Include all imports, analysis, calculation, receiving output and process exit. Do not charge either side for installation, constructing fixtures or verifying the output. Operating-system file caches may stay warm.

Use three shuffled repetitions per job and process setting and at least three per in-memory test. Repeat the experiment on a second Python version with order reversed. Compare sums of per-job median times, also reporting wins, ties, losses and the worst ratio. Require a ratio of at least 1.10 on both versions and both bytecode settings to recommend acceleration for that size. Avoid claiming payback on all functions or on untested families.
