# Reading a single integer sum

The reader expects a valid one-line ASCII sum with one to eight loops. It keeps the formula as text until the later loop clauses supply every row index. A name ending in `for` can resemble the first loop keyword. The following opening bracket identifies that occurrence as part of a field.

Clauses give the table order. Each comparison is oriented toward the earlier row by swapping operands and reversing inequalities when necessary. A missing comparison records an independent choice.

A Pratt parser then builds the final tuples directly. Multiplication binds more tightly than addition and subtraction. Each right operand consumes only tighter operators, preserving left associativity. Parentheses restart precedence, and minus can prefix an integer literal.

The reader assumes distinct names and single-digit column indices from zero through three. It performs no general syntax validation. Work and temporary storage are linear in source length under ordinary dictionary costs.
