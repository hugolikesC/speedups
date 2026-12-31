# Counting weighted joins by column

Process tables from children to parents. For each join key, store the number of matching choices and the sum of their products. A leaf adds one count and its weight per row. Given a parent row, child choices are independent. Counts multiply, and distributivity makes their weighted sums multiply too. Adding across rows preserves duplicates. A zero total still represents matches.

In a star, siblings using the same parent column share one factor. Each new sibling restricts that factor to common keys. Any factor determined by the outgoing key can multiply the grouped result once per key. At the root this key is the group label.

Separate loops handle zero, one or two child columns that differ from the outgoing key. Chains have at most one such column. Expected dictionary work is linear in input rows. Distinct keys consume memory, large integers increase arithmetic costs and final labels require sorting.
