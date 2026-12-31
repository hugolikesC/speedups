Rows with the same group label can share a join lookup without being interchangeable. In `split`, three rows have label 7. Their second join yields one, two and zero matches respectively. The three matches contribute 31, 101 and −39. Combining the rows before checking the second key can change both the count and the total of 93.

Different labels can reach identical children. In `gaps`, labels −1 and 1 select the same pairs and produce opposite totals. Replacing each label with its position among child keys would merge those groups.

Other cases expose lost duplicates, incorrect handling of ties, discarded groups with zero totals and accidental comparisons on independent edges. In `extremes`, both totals fall outside the signed 64-bit range.
