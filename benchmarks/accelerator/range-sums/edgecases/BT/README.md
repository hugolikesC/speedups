# Five nested ranges and their exact syntax trees

Four examples use all five indices. The dense case scatters repeated terms through the final stop. Its four unequal coefficients expose a column swap even when their sum stays right. The sparse case starts with an empty range. A reader must still preserve every later bound, including zero columns. Another case embeds loop keywords in names and varies the spaces between tokens. Right grouping in a product tests whether a reader preserves parentheses when multiplication would give the same value either way.

The remaining cases cover signed literals, a 63-node tree, a subtraction chain of depth 24 and an 800-character input whose long identifiers differ only at the end. Run `python3 -IBS -bb check.py` to compare the supplied answers with an independent syntax tree reader without executing the sums.
