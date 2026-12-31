# Two pricing rules with common typing errors

Each case changes one detail of a valid rule. In `bracket`, the polynomial
factors as (x − 2)(x − 5). Positions 2 through 5 cost three times the
position. The other four positions cost 18 each, giving 114 in total.

- `elsespelling` spells `else` as `esle`.
- `missingrate` references an undefined `raet` in the fallback.
- `extrafactor` adds an extra factor of x, making the predicate cubic.
- `textfee` supplies the fee as text instead of an integer.

In `premium`, only positions 2 and 4 satisfy the equality. Their charges
are 9 and 21. Five base charges of 3 bring the total to 45.

- `assignment` uses `=` for equality.
- `power` uses forbidden exponentiation for the square.
- `wrongstop` adds one to the required stop n.
- `leadingzero` writes five as the invalid decimal literal `05`.
