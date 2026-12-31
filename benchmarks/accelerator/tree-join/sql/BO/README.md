# Counting weighted matches through a join tree

The query walks the tables from children to parents. Each leaf groups rows by its link to its parent, counting duplicates and summing their weights. An inner join then associates each parent row with one summary from each required branch. A missing key removes that row.

Given a parent row, the child choices are independent. Multiplying their counts gives the number of combinations. Distributing the product of their weight sums gives every combination’s weight once. Multiply by the parent weight and add across rows sharing a label. A zero sum still keeps its count.

When a child uses the grouping key, its factors stay constant across that group. The query applies them after grouping. SQLite may allocate temporary tables and indexes. The root sorts labels numerically. Inputs must keep all intermediate counts, products and sums within signed 64-bit range, including subtotals before cancellation.
