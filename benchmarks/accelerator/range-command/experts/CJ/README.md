# Exact person-metres for progressive walks

On outing i the party covers i+1 legs each way. Pairing the shortest and longest lengths gives a round trip of (i+1)(2f+ei) metres, where f is the first length and e the increase per leg. Multiplying by the party size w+ji gives a cubic. Summing its terms produces the factored expression in the solver with denominator twelve.

Through 10,000 outings the numerator fits in one unsigned word of 64 bits. For longer schedules the solver removes factors of four and three before multiplication. The remaining bracket fits in 88 bits. Each outer factor needs at most 40 bits, so three 64-bit words suffice. The result becomes a fresh big integer.

This constant amount of work relies on the generator’s nonnegative parameter bounds and fixed arithmetic progressions. The long tests use finite differences from four literal walks.
