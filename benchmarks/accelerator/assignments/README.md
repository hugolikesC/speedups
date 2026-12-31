# Skip repetitions given only an update body

A calculator may describe a step as a handful of assignments. Its fields can depend on each other. A total might use a counter after its increment, or two positions might swap on every round. We ask whether converting those statements into one matrix pays for itself during a single call. The time to read the statements is part of every end-to-end calculation.

[Results and job medians](RESULTS.md) · [Short report](SUMMARY.md) · [Selection](CHOICES.md) · [Verify the comparison](audit.py)

## The statements

Use a tuple of one through ten names and up to twelve lines of ordinary assignments, with at most 1,024 ASCII characters altogether. Each right side uses integer literals, names, addition, subtraction, parentheses and multiplication by constant expressions. A negative literal can have a leading minus. Allow augmented assignments and parallel assignment to distinct variables on a line. Evaluate a line with the values before that line and make its updates together. Later lines observe those updates. No supplied source is executed. The [reference](model.py) reads syntax and evaluates expressions on zero and the unit vectors to recover coefficients.

For example, start with x = 3 and y = 5. After two lines `x += 2` and `y += x`, x is five and y is ten. With one line `x, y = x + 2, y + x`, x is still five and y is eight. Both updates have an exact affine representation. We use the [periodic solver](../periodic/README.md) to raise that step to the requested power.

These experiments give the readers only valid input. The methods are unsuitable for checking untrusted input. Each final row of a step has integer coefficients and an offset each of magnitude at most a million. Use at most 48 expression nodes per value, 200 in the block and depth 16. Products must have a syntactically constant operand. Keep all powered matrices and states within the periodic solver’s limits.

## Selection

Run all 24 readers on 384 generated examples and 24 familiar applications. Compare the entire step matrix with the [independent reference](model.py). Use a subset of 72 of the generated examples and all 24 familiar applications in the [development screen](screen.py). Time three shuffled blocks of all 24 readers on each program with CPython 3.13. Choose the lowest two sums of job medians, breaking ties alphabetically. Publish those choices and a fingerprint for the 24 new applications before opening the new programs.

## Confirmation

Use 12, 4,096, 200,000 and 10¹⁵ steps. A and B read the body from scratch and call the existing solver. M does the same with the basis-vector reader. D is each application's literal Python loop, omitted at 10¹⁵ steps. X is a direct mathematical shortcut for each familiar application. D and X know the program before they are called. Include the reader, step construction, checking the resulting matrix and advancing the state in the A, B and M times. Exclude imports, generating the inputs and checking the returned tuples.

Use five interleaved blocks per job, on the same Apple Silicon Mac with CPython 3.13 and then 3.15. Reverse both orders in pass two. Check the exact state on every call. There are 8,160 calls across the two passes in addition to 6,912 development timings. Report the ratio of sums of 24 job medians for every scale, rival and group separately. A consistent win requires a ratio of at least two in both passes and no job with a loss larger than 10%. Never convert a skipped loop into an estimated elapsed time.
