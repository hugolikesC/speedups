# Reading conditional sums without executing them

The reader separates punctuation with string replacements and splits on whitespace. It skips equality punctuation when comparisons are strictly ordered. Parameter names remain whole. Ordinary quadratic tests have fixed token positions for the three coefficients. Extra parentheses trigger a local scan that skips grouping tokens and preserves coefficient order.

Each expression accumulates a product before joining it to the preceding sum or difference. Both chains associate to the left. Parentheses start a fresh expression. A conditional keeps the completed expression as its true arm and recursively reads the entire alternative, preserving right association. Both branches survive parameter substitution, including when the loop is empty.

Work and temporary space are linear in source length. Each call owns its tokens and returns immutable tuples. The reader assumes valid grammar and parameters and provides no syntax diagnostics.
