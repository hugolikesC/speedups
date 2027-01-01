# Reading range sums with an operand stack

The reader imports no modules. Required spaces distinguish the loop keyword from letters inside identifiers. Each range contains only additive terms, so the reader can remove spaces there and accumulate every multiplier in its index column. Parameters and literal terms contribute to the offset. Local bindings then give each formula name its value or index.

The formula scan alternates between operands and operators. A minus at an operand introduces a negative literal. At each nesting level, products grow from the left before joining the pending sum or difference. A closing parenthesis restores the surrounding operation and supplies its operand. This preserves grouping, subtraction order and repeated terms, including zero products.

The scan uses space proportional to the input and output. It assumes valid expressions with the specified whitespace and ungrouped bounds. It provides no general Python syntax validation.
