# Summing out independent tables early

Each expression carries a bit mask of the tables it reads. At a product, each operand can sum out tables that neither its sibling nor any enclosing product needs. At an addition or subtraction, a missing table contributes one copy of that operand per row.

Suppose x, y and z come from separate tables. To sum (x + y)(x + z), first replace the left factor with the number of y rows times x plus the sum of y. Do the same for z on the right. Multiply those factors on each x row before summing. This preserves the repeated x and avoids distributing the product.

For nested products, gather the shared tables before distributing any mixed sums. Each separated term contributes immediately. Iterators multiply factors on matching rows without storing a vector per expression. Only scalar sums are cached, within one call. Many distinct mixed products can still require repeated scans. Planning can dominate small inputs.
