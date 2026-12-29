# Routing parcel tickets into shipping bands

A packing station records each parcel as a decimal ticket. Its scale interface uses an eleven-byte ASCII record without the dispatch number. This lets the same classifier handle rows supplied by the scale and rows extracted from tickets.

| Decimal positions from the left | Contents |
| --- | --- |
| 1 to 6 | Three outside dimensions in centimetres, two digits each, in any order |
| 7 to 11 | Gross weight in grams, five digits |
| 12 to 15 | Dispatch number, four digits |

The dimensions and weight are positive whole numbers that fit their fields. Leading zeros are implicit in the integer ticket and restored in the scale record. Each parcel travels separately.

## Packing rule

Under this example policy, length is the longest side and girth is twice the sum of the other two sides. A length over 70 cm or a combined length and girth over 210 cm sends the parcel to manual handling.

The station assigns one gram of dimensional weight per five cubic centimetres, rounding up. The larger of gross and dimensional weight determines the band. Above 15,000 grams the result is also `MANUAL`. Otherwise the station rounds up to a whole number of 500 gram units and returns an ASCII code from `BOX-01` through `BOX-30`. All replies are bytes.

For example, ticket `302015012500042` produces the row `30201501250`. Dispatch 0042 contains a 30 by 20 by 15 cm box weighing 1,250 grams. Its length plus girth is 100 cm. Its 9,000 cubic centimetres imply 1,800 grams, so the result is `BOX-04`.

## Sharing the calculation

Parcels from a repeated packing run can have distinct dispatch numbers and identical scale rows. Reusing a row saves parsing, checking the size limits and calculating the band.

The batch implementation removes the dispatch digits by integer division. The resulting integer uniquely identifies the fixed-width row. An ordered dictionary groups those integers before any conversion to bytes. For each distinct specification the implementation splits the fields arithmetically and compares gross weight times five with volume. Both quantities are in fifths of a gram. Rounding the larger up to a multiple of 2,500 such units gives the same band as rounding to grams first, since every band boundary is a whole gram.

Each required band label is formatted once per call. With all distinct specifications the dictionary values already follow input order. Otherwise a bulk lookup restores every position, including repetitions. The temporary integer sequence takes space proportional to the batch length and the dictionary grows with the number of distinct specifications. For small batches or little repetition, this setup can outweigh the work saved.

## Synthetic orders

The generator assigns each position a different four-digit dispatch number within a batch. Its specification depends only on the seed and the position modulo the requested number of distinct rows. The grid has 64 by 64 by 32 dimension choices and 16,384 weights, for a total of 2 to the power of 31 combinations. Both strides are odd, so neither repeats a grid position before a full cycle. This keeps all requested rows distinct within the allowed range and varies the starting row by seed. The classifier and batch implementation accept the full field ranges independently of this grid.
