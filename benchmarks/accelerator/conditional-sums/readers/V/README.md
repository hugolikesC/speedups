# Reading conditional prices with two stacks

The reader isolates the summand using the opening parenthesis and the final loop keyword. It separates punctuation with string operations and scans the resulting tokens once. A minus sign where an operand belongs marks a negative integer literal.

One stack holds values and the other holds operators and pending predicates. Multiplication closes earlier products. Addition and subtraction close all preceding arithmetic within the current parentheses. A conditional saves its comparison and three coefficient values. Closing a parenthesis attaches the pending alternatives from right to left, preserving both branches even when the stop is zero.

The fixed quadratic form usually permits direct indexing of coefficient names. Extra grouping triggers a short scan. Work and temporary storage are linear in source length. The reader assumes valid input and provides no syntax diagnostics.
