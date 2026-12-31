# Counting weighted joins without expanding the tree

Process tables in descending index order so each child finishes before its parent. A child sends one dictionary entry per matching join key. Each entry holds the number of choices in that subtree and the sum of their weight products.

Fix a parent row. Its children can choose independently, even when they use the same parent column. Their counts multiply. Distributing the product of their weighted sums gives every combination exactly once. Multiply by the parent weight and add both contributions under the outgoing key. A missing entry excludes the row. A zero sum keeps its count.

Leaves and single-child tables have separate loops. Branches probe smaller dictionaries first, which can still miss late. Each row needs at most one lookup per child. Live dictionaries can grow with the number of distinct keys. Exact integer costs grow with bit length. Only the final root labels need sorting.
