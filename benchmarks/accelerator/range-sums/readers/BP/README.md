# Reading range sums with string operations

The reader imports nothing and keeps no plans. Mandatory spaces around `for` and `in` let ordinary string splitting separate clauses without splitting identifiers such as `before` or `index`. Each bound is a sum of terms. Constants accumulate in column zero. Each earlier index contributes its multiplier to its own column, so repeated terms and arbitrary order work naturally.

The expression reader alternates operands and operators. A minus in operand position introduces a negative integer. Products accumulate before addition or subtraction, with both levels folding left. A parenthesized group supplies a single operand. Substitution preserves zero values and every binary node.

This method assumes the specified valid grammar. It allocates temporary strings and tokens and uses one recursive call per group. The tests compare expression trees with Python syntax trees and recover bound coefficients separately from zero and unit inputs.
