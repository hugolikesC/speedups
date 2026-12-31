# When a flag suppresses a score

A zero flag on an intermediate row can cancel a charge while leaving the number of matching combinations unchanged. In `switched`, group −7 has three matches and a total of zero. Group 9 has no matching child and must disappear.

In `basefee`, all flags are zero. Four matches for group 6 still owe four units each, giving sixteen. In `siblings`, removing the silent branch would change how often the other branch contributes.

The remaining cases use inclusive ties, exclusion, nested flags, a binary join key and a squared difference. Together they test whether a planner keeps the count distinct from a subtotal, even when opposite contributions cancel exactly. Every case uses exact integer arithmetic.
