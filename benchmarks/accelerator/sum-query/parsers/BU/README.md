# Reading one sum comprehension

The parser expects a valid single line of ASCII Python in the restricted grammar. Each loop binds one distinct row name to a distinct table. Splitting at the word `in` surrounded by spaces isolates each binding. Reading the preceding name from the right handles a closing bracket immediately followed by `for`. A local dictionary resolves whole names, so shared prefixes and embedded keywords cause no ambiguity.

Each optional comparison links the new row to one earlier row. The parser puts that parent first, reversing inequalities when it swaps sides. Independent loops receive the same wildcard edge.

The arithmetic scan reads signed decimal literals and fields zero through three. It folds multiplication before addition and subtraction, preserving left association and repeated operands. Only parentheses allocate saved frames. The parser assumes valid input and performs no execution. The checks compare the resulting trees with an independent traversal of Python's syntax tree.
