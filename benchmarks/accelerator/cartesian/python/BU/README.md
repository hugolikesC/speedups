# Summing products by table dependency

Each expression node records which tables it reads. At a multiplication, keep fields symbolic if the other operand or an enclosing product still needs that table. Sum away all other tables immediately. Disjoint operands therefore multiply scalar sums. At addition or subtraction, a missing table repeats the corresponding operand once per row.

Overlapping products combine exponents before summing over shared tables. Seven bits per exponent suffice for 64 leaves. Each combination of powers uses aligned fields from the same row. Cache those sums within the call. A product confined to one table can stream through iterators. Single monomials skip cache construction entirely.

One check multiplies eight independent two-field sums over 1,024 rows each. The solver multiplies eight scalar answers without constructing the 256 distributed terms. With extensive overlap, many terms can survive until the last multiplication. Distinct powers may each require a table scan, and planning can dominate tiny inputs.
