# Reading integer range totals on first use

The reader imports nothing. It splits clauses at space-delimited keywords, so names like before and inside stay intact. A range stop is a sum of constants and scaled earlier indices. Adding each contribution to its own column gives the offset and coefficients, including repeated terms and unused indices.

The expression parser spaces out punctuation and walks one token iterator. A minus in operand position consumes a decimal literal. Each group builds products from left to right before attaching them to the pending sum or difference. Parentheses start a nested group. These rules preserve precedence, associativity and every binary node.

The extra string passes cost temporary space linear in source length. The reader assumes valid input and performs no syntax validation. The checks compare against Python syntax trees and recover each bound independently by evaluating it at zero and on unit vectors.
