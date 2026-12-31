# Reading conditional price formulas

The reader starts just inside the sum and carries a character position through the expression. It builds the requested tuples directly, without a token list or a second syntax tree. A minus sign in operand position belongs to a decimal literal. After a complete operand it means subtraction.

A product takes one atom on its right. Addition and subtraction take a whole product and associate to the left. A conditional keeps the entire preceding expression and reads a full alternative, allowing another conditional there. Parentheses restart this precedence rule.

The fixed quadratic test lets the reader locate coefficient names at known operators and skip the repeated variable factors. Each read uses the supplied values afresh and preserves both branches. The reader assumes valid input, including the prescribed generator ending. It does not validate general Python syntax.
