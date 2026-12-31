# Packing an affine row into one integer

For d inputs, assign successive powers of B from B^d down to B in name order, with B equal to 2^32. The constant term occupies the units place. Addition and subtraction combine every coefficient at once. A product always has a constant operand, so ordinary integer multiplication scales the entire row. Python keeps large intermediate products exact even when cancellation comes much later.

The reader separates operators with spaces once per block. Each open parenthesis saves a running sum and a signed product. A parallel assignment collects all results before updating the names. The next line sees the new values.

Final coefficients lie within one million of zero. Adding 2^31 in each position therefore yields ordinary base B digits without carries. Flipping each sign bit gives signed 32-bit words for a single unpack per row.

This approach needs no stored plan. It assumes valid affine input and the stated coefficient bound. It does not validate arbitrary Python.
