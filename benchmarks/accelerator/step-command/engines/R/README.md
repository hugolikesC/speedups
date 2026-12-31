# Repeating affine counter updates exactly

Advance runs up to 32 ticks directly. For longer jobs it appends a coordinate fixed at one, turning offsets into matrix entries. Each new step multiplies the current period map on the left. Binary squaring then advances the state by the selected powers of that period. Literal steps finish any partial period.

Row masks skip zeros. Constant and projection rows can share immutable values. Whenever a power separates into independent fields, resets need one application, reflections need only parity and translations scale by the remaining count. A bit bound guards skipped translations.

Products of operands below 2²⁹ in magnitude accumulate separately in signed 64 bits. Even 17 such products fit. Other products use big integers. Cancellation precedes the 4,096-bit check on each completed entry or field. Larger results trigger a decline. Temporary sums need at most 8,197 bits.

Dense squaring costs cubic work in the field count. At most 50 exponent bits are needed. Returned integers have separate storage.
