# Implicit counts for unique join keys

Process tables from the highest index back to the root. Each subtree supplies a dictionary from its join key to the sum of matching weight products. A second dictionary holds only counts greater than one. An absent weight entry means no match. Zero is a valid total.

A leaf first maps keys directly to weights. If the dictionary has as many entries as rows, every key is unique. Repeated keys require another pass. With a single child whose count dictionary is empty, each matching row needs only one child lookup and one multiplication.

For a fixed row, child choices are independent. Their counts multiply, and distributivity gives the product of their weighted totals times the row weight. Adding across rows preserves duplicates. The root groups by label and sorts the surviving labels.

Multiple branches can keep several indexes live together. Frequent duplicates require storing counts alongside most totals.
