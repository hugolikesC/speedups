# Short totals with changing rates

The solver assumes a valid integer expression and a length from zero
through sixteen. An empty range returns zero. A single point follows
only the chosen branches. On longer ranges, each quadratic starts at
the first active index. Its first difference increases by twice the
leading coefficient per step, so two additions advance the test exactly.

Literal prices accumulate directly. Other alternatives receive only the
consecutive indices that select them. Constants and index sums have closed
forms. Addition, subtraction and constant scaling preserve those shortcuts.

A product of two varying expressions still needs pointwise evaluation.
Separate runs can revisit the same subtree. The checks compare 3,757 totals
with direct evaluation, including a depth 24 tree with 95 nodes and degree eight.
