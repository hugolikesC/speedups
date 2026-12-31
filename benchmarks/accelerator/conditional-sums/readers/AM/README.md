# Reading conditional sums with a local stack

The reader separates punctuation from names and decimal literals using a fixed number of string passes. It reads the formula up to the comprehension's first for clause. Parameter values enter the tree as integers. A minus sign in operand position belongs to the following literal.

Each pending operation holds a tuple prefix. Multiplication binds before addition and subtraction. Equal arithmetic ranks close from the left. A new conditional closes pending arithmetic while leaving earlier alternatives open, so nested alternatives associate to the right. Parentheses block reductions across group boundaries.

The fixed quadratic predicate puts its three names at known token positions. Extra parentheses trigger a scan for those names. The reader assumes valid inputs, preserves both branches and performs no simplification. Work and temporary storage grow linearly with source length.
