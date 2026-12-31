# Reading a single integer sum

The reader assumes a valid ASCII query of at most 1,024 characters. It accepts one to eight loops with distinct identifiers and optional field comparisons after the first loop. Each row has four fields. The parser relies on these promises and performs no execution.

The first membership keyword separates the formula and first row name from the remaining clauses. This keeps names containing keyword fragments intact. Row names map to loop positions. When the new row appears on the left, the reader swaps fields and reverses inequalities. An unfiltered loop receives the unrestricted edge.

The arithmetic stack saves pending operators and left operands. Parentheses mark boundaries. Multiplication takes precedence, and equal priorities reduce from left to right. Only decimal literals accept unary minus. No products or sums are simplified.

Each call builds its own tree in linear time and space, assuming ordinary dictionary costs.
