# Reading conditional sums with a fixed quadratic test

The reader isolates the expression between the opening parenthesis and the final generator clause. A fixed number of string passes separates operators and parentheses. Splitting on whitespace keeps names such as `before` intact.

The parser builds products from left to right before combining terms with addition or subtraction. Parentheses start a fresh expression. At a conditional, the completed expression supplies the first branch. Reading the alternative recursively preserves right association and keeps both branches even for a constant test.

The quadratic test always has the same three coefficient positions. The scanner reads those names and the comparison directly, skipping redundant parentheses when necessary. This avoids building arithmetic nodes for the test.

Work and temporary storage grow linearly with source length. The reader assumes valid restricted input and uses no saved plan.
