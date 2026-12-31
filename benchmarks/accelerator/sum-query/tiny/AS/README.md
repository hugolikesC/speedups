# Count completions before evaluating a sum

A formula reading only the first table can still depend on later tables through the number of valid completions. Work backwards from the leaves. Add the weights of matching child rows and multiply counts from separate branches for each parent row. Identical rows contribute separately. When only one table varies in the formula, pass ancestor counts down to that table too.

For several referenced tables, discard failing prefixes and align the surviving rows by column. Integer streams evaluate the arithmetic without walking its syntax for every match. Independent factors can be summed separately.

This suits queries with at most 4,096 combinations and 128 rows per table. Dense joins can still require thousands of row references. On very short inputs, counting and stream setup can outweigh the arithmetic saved.
