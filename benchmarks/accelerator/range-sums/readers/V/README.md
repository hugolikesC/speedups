# Reading range sums without imports

The reader expects valid one-line sums. Spaces around the loop keyword distinguish clauses from identifiers such as forIndex. Each stop ends at its first closing parenthesis because the grammar excludes grouping there.

A local dictionary starts with the supplied integers. After each bound, the reader adds the new index with its position. Constants accumulate in the first column. Each earlier index contributes its multiplier to its own column, even when it occurs several times.

String replacements separate the five punctuation marks. A shared token iterator feeds recursive calls for parentheses. Each call completes products before folding additions and subtractions from the left. A minus at an operand position starts a negative literal. These rules retain every binary node.

The reader trades temporary strings for simple scans and requires no parser imports. It assumes the caller has checked syntax and limits.
