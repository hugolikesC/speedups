# Counting pixels in concentric diamond rings

In one quadrant, let j be the slot and k the ring index minus j. For n rings these coordinates are nonnegative and j + k < n. The inlay area is (w + a j)(h + b k), using the starting dimensions and increments from the expression.

Adding a slack coordinate gives triples summing to n − 1. There are C(n + 1, 2) triples. To weight each by j, mark one of the j units. Removing it splits that coordinate into two parts, giving C(n + 1, 3) choices. The same holds for k. Marking both independently gives C(n + 1, 4) choices for the product jk.

Zero and one ring have direct answers. For larger patterns the solver combines the counts, multiplies by the copy count and performs one exact division. The operation count stays fixed while integer sizes grow. This formula assumes the given slot bounds and linear dimensions. The checks cover all 672 dimension and increment combinations.
