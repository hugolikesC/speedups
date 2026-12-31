# Reading conditional costs without a token list

The reader keeps a cursor in the original text and constructs the requested tuples during parsing. It scans whole identifiers before looking up parameters, so a name like x1 stays distinct from the index x. Negative literals become signed integer leaves.

Multiplication binds more tightly than addition and subtraction. Returning to the caller at equal precedence groups arithmetic from the left. Parentheses restart parsing at the lowest precedence. A conditional keeps the completed expression as its true branch and reads the entire alternative at that same low precedence, preserving right nesting.

Each guaranteed quadratic has exactly two plus signs. They locate the second and third coefficients without building a polynomial tree. This shortcut depends on the prescribed grammar. The reader assumes valid input, retains both branches and keeps no state between calls.
