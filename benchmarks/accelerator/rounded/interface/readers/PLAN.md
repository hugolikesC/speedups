# Reduce the cost of reading a rounded formula

The [checked method](../RESULTS.md) saved time on long sums. It still has to import the general syntax reader, parse the source, check it and collect polynomial coefficients before starting the arithmetic. This study tests 24 partial readers on ordinary application inputs. A partial reader can return a result or decline. On a decline the general reader handles the original text. Every input starts without a saved syntax tree.

## Protocol before measuring

1. Check the [candidate readers](solvers) against the public 0.29.0 reader on application formulas, signed arithmetic, changes of scale, operator precedence, many terms and the [review examples](samples). The [screen](screen.py) checks 3,645 examples including out-of-grammar text. A wrong tuple, a mutation or an unexpected exception makes a candidate ineligible. A finite comparison cannot establish equivalence for all inputs.
2. Apply the same input checks to every partial reader before timing its translation and, if needed, the original fallback. The baseline is the original complete reader. Time a single translation including input checks, starting from a source string and dictionary of parameters, stopping with the five typed arguments. Run in one interpreter with imports already paid. Check every full tuple immediately afterward. Time the full sum separately before drawing conclusions about application costs.
3. Use 24 existing formulas with seeds 134405 plus the zero-based application index and n equal to 8, 200,000 or 10¹⁵ as development cases. Use six more formulas for each of 24 [other applications](workloads) with seed 209451 plus the index as transfer cases. In each group use nine shuffled blocks per input. Use Python 3.13 then 3.15. Reverse the orders of jobs and methods in pass two. Choose the smallest sum of per-job medians on the 72 development problems in pass one. Break ties by the published order.
4. Require a ratio of at least 1.25× against the complete reader on the second set in both passes. Include all losses. A gain on these applications justifies deeper testing. Changing a public method requires separate checks of grammar and mathematical behavior plus timings from process launch.

All measurements are for the restricted arithmetic syntax. A caller who already has five typed arguments can skip the formula layer entirely.
