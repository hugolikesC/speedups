# Reversing signed ledger entries

Each case pairs a written charge rule with its exact horizon and expression tree. The trees preserve grouping, substitute signed parameters and keep both branches even when a rule is inactive. An empty ledger still has a complete tree.

The last sale reverses at a double root one position below 10¹⁵. A second rule reverses only between two roots separated by two positions. At that single position the expanded quadratic evaluates to one despite a constant term near −10³⁰. Overlapping reversal windows restore the original sign wherever both apply.

The checker reads syntax as data and compares the result with the handwritten trees. Independent price formulas use integer intervals, exceptional positions and a difference of squares. Checks cover all short ledgers plus selected large positions. Three extra probes inspect the unused empty-ledger rule.
