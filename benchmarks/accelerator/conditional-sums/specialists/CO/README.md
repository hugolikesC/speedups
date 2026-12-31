# Pricing shelf rows by tariff prefixes

The solver prices one shelf across the whole aisle and across the entrance section. It multiplies the full rate by the tall fixture height in rows, then deducts the missing rows near the entrance. The gate removes exactly one bay at its local height and tariff when present. Multiplying by bay width converts the result to weekly cents.

The promotional quadratic is monic. For integer positions, twice the position plus the linear coefficient must have absolute value at most the integer square root of the discriminant. Rounding the lower bound upward and the upper bound downward preserves both boundary ties. Clipping gives the promotional length in each prefix.

This takes a fixed number of integer operations. It assumes the generated nonempty aisle contains the promotional centre, the two linear predicates have unit slope, and the gate may sit just beyond the last bay.
