# Scheduling costs with restricted arithmetic

Each rejection changes one operator or parameter type. `division` uses
floor division, `exponent` raises a difference to a power and `remainder`
uses modulo. All three operators fall outside the allowed arithmetic.
`negation` applies unary minus to a name. Only decimal literals may carry
that sign.

`flag` supplies a Boolean stop. `decimal` gives the linear coefficient as
a float, even though its value is integral. `text` supplies a numeric string
for the fee. `sequence` passes a list as the bonus. The sole slot never
selects that branch, but its parameter still requires a plain integer.

The corrected tariff doubles the slot index and adds three on slots two
through five, charging six elsewhere. The corrected penalty uses repeated
multiplication to square the displacement, replacing the charges at slots
one and six with three each.
