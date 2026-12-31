# Reading conditional pricing expressions

The reader imports no modules. It isolates the expression using the fixed comprehension suffix, separates punctuation from names and walks the tokens once. The prescribed quadratic places three coefficient names at known offsets. Extra grouping in a predicate triggers a scan for those names and the comparison in source order.

A stack holds incomplete tuples. Each incoming arithmetic operator finishes earlier operators of equal or higher precedence within the current parentheses. An incoming conditional finishes arithmetic but leaves an earlier conditional open, so alternatives associate to the right. Completing a tuple attaches its final child without simplifying either branch.

Token processing and temporary storage grow linearly with source length. The reader assumes valid inputs and the fixed predicate grammar. Tests compare complete tuples against an independent traversal of Python syntax trees.
