# Reading one sum comprehension

The reader expects a valid single ASCII line in the specified language. Each loop binds an identifier to a table name. Both names need spaces around the intervening keyword `in`. Splitting on that marker isolates the bindings even when an identifier ends in `for` or a closing bracket touches the next keyword. Row names stay as bytes for lookup. Returned table names are strings.

Each condition gives one edge with the earlier table first. Swapping operands reverses ordered comparisons. Independent loops receive the standard wildcard edge.

After removing spaces from the arithmetic, a byte cursor reads signed decimal integers and indexed fields. It completes products before reducing additions and subtractions from the left. Parentheses save and restore those pending operations. The resulting tree preserves repeated operands and literal zero.

Each call builds its own bindings. Work is linear in line length for the bounded grammar. The reader assumes valid syntax and provides no general Python validation.
