# A second test of the small-input boundary

[First test](SELECTION.md) · [Original methods](COMPONENTS.md) · [Revised function and collector](cutoff.py)

The first rule selected a tiny solver for a product of up to 4,096 rows, provided no single table had more than 128 rows. All six two-table comparisons with 64 rows on each side lost time. We used this failure to propose another rule. Do not treat results on the earlier cases as validation of the change.

## Freeze the response to the failure

C calculates the lengths and requires the largest to be at most eight. Within that limit, route at most one combination to AE, up to 16 to BD and up to 256 to V. Otherwise run the BU scalar method. For longer tables, avoid calculating the product. The method still has to pay for the size test on every call.

Compare with the original rule A, the earlier grouped reducer B and the fixed scalar solver F. Include each author’s direct comprehension D for products of 4,096 rows or less. D consumes the original dictionary. The other methods consume a parsed expression and tuples. This favors the reducers in comparison to the actual work a caller may have to do. All measurements are of calculation after imports. None include syntax reading or public row checks.

## Decide on fresh workloads

Reserve 24 new generated formulas, twelve for two tables and four each for three, four and five tables. Generate equal lengths of 1, 2, 4, 5, 8, 12, 16, 32, 63, 64, 65, 96, 128 and 1,024 for all of them. Include eight uneven pairs per two-table application by taking table prefixes. The short and long lengths are 1 and 64, 3 and 80, 8 and 128, and 16 and 256 in both orders. Count these separately so that equal and uneven jobs can be distinguished.

Use nine interleaved calls per method and job, once in each order on CPython 3.13 and 3.15, for 36,144 calls across both passes. Require each resulting integer to agree with two implementations and with the literal calculation wherever D is present. Compare sums of individual job medians on all 432 jobs. Report 64-by-64, all two-table jobs, uneven pairs, more than two tables, and small cases eligible for the new rule separately.

To call this a repair, the sum of revised times must be lower than A's in both passes on the 64-by-64 set. On that set C must not be more than 10% slower than F on any job. To recommend the selector for general use also require at least 5% lower total time than the fixed F in both passes across all 432 jobs. A gain against the old rule can still leave a simpler solution ahead. Report every loss and do not discard cases that fail a target.
