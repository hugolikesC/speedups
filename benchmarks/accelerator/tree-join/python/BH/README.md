# Counting tree joins by column

Process tables in reverse order. Each child sends its parent a dictionary mapping a join key to the number of matching subtree choices and the sum of their weight products. Combine siblings on the same parent column by intersecting their keys and multiplying corresponding counts and totals.

Once a parent row is fixed, its child choices are independent. Their counts multiply, and distributivity gives the product of their totals times the row weight. Add contributions for the same output key. A factor on that key can be applied once after grouping. Zero totals retain their counts.

A sample of larger tables selects direct iteration, counting repeated rows, counting projected rows or grouping weights by relevant keys. Every route accounts for every row. Misleading samples can add dictionary work. Space grows with distinct retained keys and integer sizes. Only the final labels require sorting.
