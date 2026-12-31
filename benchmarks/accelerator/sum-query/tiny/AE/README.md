# Small sums with a fixed scratch array

A single possible selection needs only predicate checks and one expression walk. With no remaining filters, simple sums and products use column totals. Multiplication within one table pairs fields from the same row. Independent table positions choose separately even when they share the same data.

For other queries, store one current row per table and keep literals and intermediate integers in a scratch array. Each arithmetic instruction runs when its last varying input becomes available. Later loops reuse that value. Singleton rows are known immediately. Failed comparisons prune the remaining choices, and unused independent tables multiply the answer by their lengths.

This suits small products with selective tests or reusable prefixes. Dense matches and formulas depending on the innermost row can still require work for every selection.
