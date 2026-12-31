# Reading a sum query in one call

The reader accepts a single ASCII sum comprehension over one to eight named tables. Each row has four fields. A later loop can compare one field with a field of any earlier row. The reader puts the earlier row first, reversing inequalities as needed. A loop without a filter gets the independent edge.

Spacing brackets, parentheses and arithmetic operators before splitting leaves identifiers intact. The parser descends into parentheses and folds products before sums and differences. Both levels associate to the left. Unary minus belongs to an integer literal. Field references retain their row names until the loop clauses establish the table order. A final traversal substitutes table indices without simplifying the tree.

The reader keeps no cache and never executes source text. It relies on the promised grammar and size limits. The checks compare normalized outputs against an independent traversal of Python’s syntax tree.
