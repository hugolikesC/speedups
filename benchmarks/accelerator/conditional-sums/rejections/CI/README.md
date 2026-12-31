# Integer booking charges and launch credits

Each case changes one part of a valid quote.

- `boolean_stop` supplies True instead of an integer.
- `excess_stop` exceeds the slot limit by one.
- `fractional_fee` supplies a floating point fee.
- `excess_fee` exceeds the fee limit by one.
- `low_coefficient` falls one below the minimum quadratic coefficient.
- `fractional_literal` uses a fractional price literal.
- `excess_credit` falls one below the minimum signed literal.
- `true_division` uses a forbidden operator yielding fractional charges at odd paid slots.

The corrected booking quote adds twice the index to the fee for slots 2 through 6 and nine elsewhere. The launch offer credits both roots of the quadratic and charges 200 plus the index thereafter. Totals can exceed the input limits.
