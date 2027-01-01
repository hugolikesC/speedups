# Spaces around sum and range calls

One case separates only the outer function name from its opening parenthesis. Another separates only the range call. A compact three-loop example and its widely spaced twin must produce identical bounds and expression trees. The longest example uses all 800 characters with two internal gaps that survive trimming.

Other cases put familiar keywords inside identifiers, combine repeated index terms and mix subtraction with negative literals. The five-loop example reaches the degree limit and includes an empty range. Its later bounds must still appear. A zero multiplier must also survive as a node.

The checker compares hand-written expectations with Python syntax trees. It collects terms in each bound and records the original arithmetic grouping without running any comprehension.
