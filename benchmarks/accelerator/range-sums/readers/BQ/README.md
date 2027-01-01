# Reading range totals without parser imports

The required spaces around each loop keyword distinguish it from letters
inside names. Replace those spaced keywords with two separators outside
the grammar, then remove spaces. Each range now splits into additive terms
without tracking parentheses. Parameter values and decimal terms increase
the offset. Every occurrence of an earlier index adds its multiplier to
the corresponding column.

The expression reader separates punctuation with string operations. It
tracks a completed sum and a pending product. Multiplication extends the
product before addition or subtraction can consume it. Both levels combine
from left to right. Parentheses save and restore that context on a stack.
A minus in operand position introduces a negative integer. Zero remains
a valid operand throughout.

This costs several short string scans and temporary tokens. It needs no
imports or retained plans and assumes valid input, including the spacing
rule and ungrouped bounds.
