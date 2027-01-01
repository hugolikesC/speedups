# Reading a range sum in two passes

The reader imports no modules. It splits the loop clauses at keywords
surrounded by spaces, so names such as before and inflow remain intact.
Each stop is a sum of terms without grouping. Constants and parameters
contribute to the offset. Each occurrence of a previous index adds its
multiplier to the corresponding column.

Once all names have values or index positions, the reader splits the
summand into tokens. A minus at an operand position starts a negative
literal. Products accumulate from the left before the pending addition
or subtraction is joined. Parentheses save this partial expression on a
stack. Closing a group supplies one operand to the surrounding expression.
No arithmetic node is simplified.

This assumes the promised syntax and parameter types. Splitting allocates
temporary strings proportional to source length. Each call processes its
own source without caching or executing it.
