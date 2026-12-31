# Separating a sum formula from its loops

The first standalone `in` must follow the first loop variable. Splitting the preceding text once from the right isolates that name. Removing the trailing `for` leaves the formula, even when a closing bracket touches the keyword or a name ends in `for`.

The parser reads the loops first so each field maps directly to its table index. A single table needs no edge list. For each later loop, the parser records an unconditional edge or puts the earlier field on the left, reversing inequalities when swapping operands.

The arithmetic scan builds products before completing sums and differences. An explicit stack saves pending operations across parentheses. This preserves left associativity and retains repeated terms.

The reader assumes valid single-line ASCII queries with distinct names, four fields per table, decimal integer literals and up to eight loops. It neither executes the query nor validates arbitrary Python.
