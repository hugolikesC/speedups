# Reading a sum query without executing it

The reader expects a valid single ASCII line with one to eight loops. Each loop places the keyword `in` between identifiers, with spaces on both sides. Splitting there isolates declarations even when a row name ends in `for`. Reading the last word of each left fragment identifies the row. Its loop position determines the column references in the formula.

Within comparisons, removing spaces leaves fixed three-character subscripts. The reader locates the first opening bracket, measures the operator and puts the earlier row on the left. Swapping sides reverses ordered comparisons. Unfiltered loops receive the prescribed independent edge.

The arithmetic scan accumulates products before reducing addition or subtraction from the left. Parentheses save the pending operations on a stack. A minus in operand position starts a signed decimal literal. Work and storage are linear in query length. The parser assumes the promised grammar and provides no general Python validation.
