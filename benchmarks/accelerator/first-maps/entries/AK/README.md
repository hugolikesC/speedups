# Loose stock after packing cartons

A warehouse catalog lists products sold in cartons of eight. Each stock
record is a nonnegative integer up to 10 to the power of 12. Its low
16 bits hold the on-hand count. The higher bits identify the product.
Each result gives the number of loose units left after filling as many
whole cartons as possible for that row. Product 27 with 43 units, for
example, fills five cartons and leaves three units.

The generator steps through a million product numbers with stride 7919.
The stride is divisible by neither two nor five, so it is coprime to the
catalog size. The first 8192 product numbers are therefore distinct.
The seed chooses the starting point and a quantity adjustment. Generated
quantities range from 0 to 4095. Even the largest catalog number with
a full 16-bit count fits within the input limit.

The single-record calculation extracts the count and takes its remainder
on division by eight. Since the product number contributes a multiple
of 65536, it cannot affect that remainder. Eight is a power of two, so
the batch calculation needs only the lowest three bits. It maps the
built-in bitwise AND over the records and a repeated mask, preserving
order and duplicates with constant extra space beyond the output tuple.

The shortcut assumes a fixed carton size of eight. A different size
may require extracting the full count and dividing again. For a tiny
batch, setting up the iterators can cost more than the arithmetic saved.
