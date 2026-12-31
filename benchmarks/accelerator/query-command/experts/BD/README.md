# Bytes in two-link reading bundles

The incoming link contributes the starting and middle document sizes. The outgoing link contributes the destination size. Each matching physical pair counts separately, even on a return trip.

At most 32 candidate pairs use direct comparison. Otherwise, index the shorter table by middle ID. Use an array when the ID span fits two slots per indexed row and a hash map otherwise. Each probe adds the matching group’s sum plus its count times the probe’s contribution. Expected time is linear in both lengths. Storage is linear in the shorter length.

Store each group as 32,768 times its signed sum plus its count. The count fits 15 bits, so a signed right shift recovers even negative sums. The packed magnitude is at most 16,384 × (2,000,000 × 32,768 + 1). Every partial answer is bounded by 16,384² × 3,000,000 in magnitude. Both bounds fit signed 64-bit arithmetic. The result is a fresh big integer.
