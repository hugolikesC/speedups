# Reading range sums in one pass over the tokens

The reader imports no modules and keeps no plans between calls. It splits on the space-delimited word for, so names such as before and for2 stay intact. Each range contains a single ungrouped stop. Its constants and substituted parameters contribute to the first column. Every occurrence of an earlier index adds its multiplier to that index's column.

Reading the loops first binds all variables before the expression is parsed. Spaces around punctuation separate tokens. At each parenthesis depth the reader extends a product immediately and defers addition or subtraction until the product ends. Both folds work from the left. A minus where a value is expected introduces a negative integer.

This assumes valid input and preserves even operations on constants. Temporary strings and tokens cost linear space. Run `python3 -IBS -bb check.py` for an independent syntax tree comparison.
