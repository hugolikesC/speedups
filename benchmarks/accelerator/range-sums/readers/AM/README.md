# Reading range sums with a two-level expression stack

The reader imports no modules. It assumes valid input. Required spaces around each `for` distinguish loop boundaries from identifiers like `before`. Each stop ends at its first closing parenthesis because stops cannot contain groups. A local copy of the parameters acquires each index in loop order. Adding terms into a zero-filled row preserves repeated coefficients and missing columns.

The expression reader inserts spaces around five punctuation marks and splits the result into tokens. A minus where an operand belongs introduces a decimal literal. A product absorbs its next operand before a pending addition or subtraction can close. Reducing equal-precedence operations left to right preserves the exact tree. Parentheses save and restore these pending operations.

The fixed string passes take linear space and time on the specified inputs. They allocate temporary strings. The reader retains nothing between calls and does no general syntax validation.
