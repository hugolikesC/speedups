# Reading affine assignments with packed integers

Each variable starts as a different power of 2⁴⁰. The first name gets
the highest power and the offset occupies the units place. One immutable
integer then represents a whole coefficient row. Addition and subtraction
preserve this representation. A syntactically constant operand represents
its actual integer value, so multiplication scales the other row exactly.
Python integers retain all intermediate carries until the final extraction.

The reader separates operators with spaces. It keeps a running sum and
a signed product, saving both at each opening parenthesis. Multiple targets
receive their values only after every expression on that line is read.

At the end, add 2³² at each digit position. Every biased coefficient lies
between zero and 2⁴⁰ because its magnitude is at most one million. Skipping
each leading byte leaves the original signed 32-bit value.

This method assumes valid, bounded affine input. It builds no syntax tree,
executes no source and retains no plan between calls.
