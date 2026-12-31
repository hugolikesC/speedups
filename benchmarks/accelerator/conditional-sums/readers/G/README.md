# Reading a conditional price formula

The reader separates operator characters and parentheses with spaces, then
splits the line into tokens. This takes a fixed number of passes over at most
1,024 bytes. It needs no imports, generated code or tables from earlier calls.

A Pratt parser gives multiplication higher precedence than addition and
subtraction. The right operand stops before another operator of equal
precedence, so subtraction groups to the left. Parentheses restart parsing at
the lowest precedence. A conditional takes the completed expression as its
first branch and reads the alternative from the lowest precedence. This makes
chained alternatives nest to the right.

The fixed quadratic test lets the reader locate three parameter names by
position after ignoring redundant parentheses. It keeps both branches even
for an empty range. These shortcuts assume valid input in the specified grammar.
