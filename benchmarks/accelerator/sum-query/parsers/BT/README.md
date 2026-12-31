# Two stacks for a single sum query

`parse` takes a valid one-line ASCII sum comprehension up to 1,024 characters
long. It returns table names in loop order, comparison edges and the original
arithmetic tree. The reader trusts the restricted grammar. It never runs the
query.

The loop clauses give each row name a table number before arithmetic parsing
starts. Brackets separate fields even when the operator touches both sides.
Comparisons put the earlier table first, reversing inequalities when needed.
A loop without a condition gets an independent edge.

A bare field or signed integer over one table bypasses both stacks. Otherwise
the reader pushes operands and operators separately. Multiplication takes
priority over addition and subtraction. Reducing equal priorities first
preserves left association. Parentheses stop reductions at the current group.
Unary minus belongs only to integer literals. No constant folding occurs.

The checks compare complete trees and edges with an independent traversal of
Python's syntax tree.
