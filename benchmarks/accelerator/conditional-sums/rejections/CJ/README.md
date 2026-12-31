# Nonzero thresholds in venue plans

Each case changes exactly one right operand. Every comparison requires
literal zero, even when a different threshold makes sense in Python.

In the staffing plan, `strict` tests below one, `negative` tests equality
with minus nine, and `maximum` tests above one million. `named` uses a
cutoff parameter worth six. Restoring zero assigns seven staff to three
slots, four to two slots, two to two slots and one to the remaining
three. The total is 36 staff slots.

In the seating plan, `inclusive` requires at least four, `doubled` compares
against two units worth eight, and `minusone` caps the score at minus one.
`moving` uses the squared row index plus one. With zero thresholds the
seven rows contain 58 seats.
