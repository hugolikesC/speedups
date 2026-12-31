# How concentrated are incoming links?

Compare each page in `counts` with each page in `counts2` that receives fewer incoming links. Add the differences in their incoming link counts. The result measures incoming links summed over page pairs. When both tables represent the same snapshot, each unequal pair contributes once. For counts of 0, 1 and 4, the gaps add to 8. For nonnegative counts with a positive sum, dividing the total gap by the page count times that sum gives the Gini coefficient.

The specialist counts frequencies on each side and visits distinct link counts in ascending order. At each level, multiply the number of lower pages by the level and subtract their combined links. Each first-table page at that level contributes this gap. Updating the second-table totals afterwards excludes ties and preserves duplicate rows.
