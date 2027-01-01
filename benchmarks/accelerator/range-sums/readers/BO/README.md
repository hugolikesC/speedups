# Reading range totals with a local symbol table

The reader accepts the guaranteed grammar for one to five loops. It marks space-delimited keywords before removing spaces, so names such as `before_in` survive intact. Each symbol supplies a bound column, an increment and an expression leaf. Parameters contribute to column zero. An index gets its own column after its bound is read. Adding each term to its column therefore combines repeated indices and preserves missing coefficients as zeros.

A stack holds left operands and operators. Each incoming operator reduces earlier operators of equal or higher precedence up to the nearest opening parenthesis. This preserves left associativity and grouping. A minus in operand position consumes a decimal literal.

The reader imports nothing and retains no plans. String passes allocate temporary copies. It assumes valid input. Run `python3 -IBS -bb check.py` to compare trees and probe each bound at zero and unit vectors.
