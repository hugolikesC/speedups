# Splitting a sum comprehension at loop boundaries

The reader expects one valid ASCII sum comprehension with up to eight loops. It finds the first loop before parsing the arithmetic. A field name ending in `for` can imitate the keyword when followed by spaces. A following opening bracket identifies the field. Later loops can start immediately after a comparison’s closing bracket, so the reader inserts a space there before splitting.

Loop order assigns row numbers. Each comparison puts the earlier row first and reverses inequalities when needed. An independent loop receives the standard wildcard edge.

The arithmetic scan removes spaces, folds products from the left and delays addition or subtraction until a product ends. Parentheses save and restore that state. Zero factors and repeated columns stay in the tree. The parser assumes the promised syntax and field bounds. It never runs the query. The checks independently traverse Python syntax trees.
