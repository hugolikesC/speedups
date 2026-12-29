# Picture frame catalogue categories

A stock export lists each physical frame separately. A catalogue importer needs a readable category path for every row, in the order received. Each printable ASCII record starts with a four-digit category code followed by a lot identifier and a frame number. The last two fields identify the piece. Only the category determines its path.

For example, `3314,L00000001,F4102` gives `Frames > Box > Oak > 25 x 40 cm`. The first digit selects the profile and the second selects the surface. The last two digits specify width and height in that order. Each dimension starts at 20 cm and increases by 5 cm per step. The integer intermediate is the category number. A leading zero still denotes the first choice for its digit.

## Sharing work within one import

The direct version parses the code and formats the whole path for each record. The batch version looks up the four code bytes before parsing. This is exact because codes always have four decimal digits. A repeat can reuse the complete path even if the lot and frame number differ.

On the first occurrence of a code, the batch version splits its number into two pairs of digits. One table holds the profile and surface text, and another holds the dimensions. Both fill on demand. For example, 3314 and 3341 share the same prefix, while 3314 and 1214 share the dimensions. Even a batch of distinct categories needs at most 100 different prefixes and 100 different sizes.

The two tables and the dictionary of complete paths exist only during the call. The dictionary has one entry per distinct code, at most 10,000. The result takes one reference per record. Small batches with little overlap can pay more for these lookups and allocations than for direct formatting.

## Synthetic lots

The seed supplies the lot number. Frame numbers increase from one, so rows are distinct. At each position the generator uses the remainder after division by the requested category count. It maps these remainders to codes by taking a seed-dependent start and stride modulo 10,000. The stride ends in 3 and shares no factor with 10,000. Consequently all remainders in the supported range select different categories. The batch implementation also accepts arbitrary permutations, repeated records and mixed lots.
