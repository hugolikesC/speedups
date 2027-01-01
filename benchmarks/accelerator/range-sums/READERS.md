# Reading a sum without running it

A nested sum contains two bits of information an arithmetic engine needs. Which positions does it visit, and what is the value at each one? These [24 readers](readers) were written to recover both from an expression with known syntax. The [192 examples](edgecases) carry their own expected outputs. This collection separates reading from computing the sum. The public [range-sum API](../../../docs/range-sums.md) takes structured input directly.

For example, take `sum((i-j+1)*c for i in range(n) for j in range(i + 1))` with `n = 10**12` and `c = -3`. The expected description is

```python
bounds = ((10**12,), (1, 1))
expr = ("*", ("+", ("-", ("var", 0), ("var", 1)), 1), -3)
```

The second row means that `j` takes values from zero through `i`. The three operators remain in the input order. Which arithmetic to use for these bounds is a separate question.

## Input contract

Each example is a single printable ASCII line of at most 800 characters. The generator has one to five nested ranges with zero start and unit stride. Each stop is an affine expression in earlier indices, with nonnegative integer constant at most 10¹⁵ after substitution and coefficient at most eight per index. Names are distinct, start with a letter and may include digits and underscores. A dictionary supplies precisely the required integer parameters.

Expression leaves are indices, decimal integer literals or supplied parameters. Values of non-index leaves have magnitude at most a million. Expressions allow grouping, addition, subtraction and multiplication. Unary minus is limited to a decimal literal. The depth limit is 24, the node limit is 63 and the sum of degree and loop count is at most ten. The [main study](README.md) explains the degree rule.

Readers assume these restrictions. Never use them to validate untrusted text. Run the following check only in a trusted checkout because it imports the supplied reader and fixture modules.

## Check

```sh
python3 -IBS -bb benchmarks/accelerator/range-sums/check_readers.py
```

The [checker](check_readers.py) parses each example with Python's syntax tree library, independently constructs the two tuples and compares their structure and leaf types with the supplied answer. The source strings are never executed. Each reader then receives a copy of the argument dictionary. The checker requires the same exact tuples and unchanged argument values.

All 24 readers matched all 192 examples on CPython 3.10 through 3.15. That is 4,608 comparisons per interpreter. Repeating an example on several versions tests compatibility. It adds no new input cases. The checks establish neither complete grammar coverage nor a speed advantage.
