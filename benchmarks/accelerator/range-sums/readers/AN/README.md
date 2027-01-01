# Reading range totals with a single expression stack

The reader has no imports or retained plans. Splitting at a space,
the word `for` and another space preserves identifiers such as
`before_range_in_summary`. Each clause introduces one index. While
reading its stop, the local dictionary holds integers for parameters and
tagged tuples for earlier indices. Repeated terms add to the same column.

String replacements separate the expression’s punctuation. Within each
parenthesis level the reader extends the current product before joining
it to the pending sum or difference. Both operations fold from the left.
A closing parenthesis supplies one operand to the enclosing level.
A minus sign where an operand begins belongs to a literal. Zero terms
and grouped operations survive unchanged.

This trades several short string copies for simple token handling.
The method relies on valid single-line inputs, spaces around clause
keywords and ungrouped bounds. It does not validate arbitrary Python.
