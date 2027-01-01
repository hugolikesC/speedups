# Reading a minus next to a signed literal

In `-7--2--0`, the first minus starts a literal. Each later pair contains a subtraction followed by the next literal’s sign. The expected tree keeps both subtractions even though negative zero becomes zero and the range is empty. Three more cases mix adjacent signs with multiplication, nested groups, extra spaces and signed parameter values. Folding constants or grouping subtraction from the right changes these trees.

The remaining cases put keywords inside names, repeat coefficients in shuffled bound columns and distinguish two long names near the end of their shared prefix. The longest input occupies 800 characters. A subtraction chain with a grouped final operand reaches 63 nodes and depth 24.

The checker independently reads Python syntax trees and compares every tuple and leaf without running any sum.
