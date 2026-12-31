# Zero factors in repeated assignments

Multiplying a field by zero clears both its coefficients and its constant offset. The first two blocks test this rule with a previous offset and with zero on either side of a product. A parallel reset keeps the old value available to another target on the same line.

One block multiplies by a constant too large for 64 bits before a final factor cancels the product. Another saves a count after opposing terms cancel, then multiplies the count by negative zero. Longer examples rebuild cleared fields, rotate ten similarly named fields and combine nested constants with subtraction.

The checker walks the syntax tree using integer arithmetic. The zero vector reveals each offset. Subtracting it from each basis response recovers the corresponding coefficient column. The checker also compares final values on 24 signed vectors per block.
