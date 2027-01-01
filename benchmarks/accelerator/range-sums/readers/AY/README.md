# Reading range sums without parser imports

The reader splits at space-delimited `for` keywords. Within each clause it separates the index and `in` before removing spaces from the range call. Names containing keyword fragments stay intact. Since stops have no grouping, each plus-separated term contributes directly to the offset or one coefficient. Repeated terms add to the same slot.

Five string replacements separate the expression punctuation. The reader expects an operand at the start of each group and after each operator. A minus there introduces a negative literal. It joins factors from the left before completing each addition or subtraction. Parentheses save the unfinished sum and product on a stack. Closing a group supplies exactly one operand to its parent.

This trades temporary strings for built-in scanning and no imports. It assumes valid input with the specified keyword spacing. It neither validates arbitrary syntax nor executes the source.
