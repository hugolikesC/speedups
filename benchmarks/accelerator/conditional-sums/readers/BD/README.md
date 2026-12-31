# Reading conditional range sums

The reader separates punctuation with string replacements and splits on whitespace. It needs no imports, compiled patterns or saved state. Names resolve against the supplied parameters while the loop variable remains symbolic. Only a minus in operand position belongs to a negative literal.

Each expression keeps a pending product and a pending sum or difference. Completing products first preserves precedence. Folding operators of equal precedence from the left preserves subtraction order. Parentheses start fresh expressions. A conditional takes the completed arithmetic tree as its first branch and recursively reads its alternative, retaining both branches without testing the comparison.

The prescribed quadratic puts coefficient names at fixed token positions. Extra parentheses trigger a local scan of that condition. This shortcut assumes the promised grammar. The reader neither validates arbitrary Python nor supports reordered polynomial terms.
