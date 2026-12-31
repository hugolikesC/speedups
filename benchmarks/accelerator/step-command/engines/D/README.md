# Advancing an affine schedule

Each flat row stores the field coefficients followed by its translation.
The same multiplication routine acts on a state column or composes two
maps. Separate output buffers keep every row on the same input snapshot.
Rows with a single coefficient of one or minus one can copy or negate
the coefficient columns directly.

Short runs use at most 64 literal steps. For longer runs the engine
composes one period in schedule order. Each square doubles the number of
periods represented. Applying the powers selected by the binary period
count and then the leftover steps gives the requested state.

The engine declines completed fields or matrix entries beyond 4,096 bits.
Products can cancel, so partial sums are allowed up to their mathematical
bound of 8,197 bits for 16 products and a translation. There is no unused
final square.

With d fields, p steps per period and q complete periods, dense powering
takes O(d³ × (p + log(q + 1))) integer operations and O(d²) working storage.
