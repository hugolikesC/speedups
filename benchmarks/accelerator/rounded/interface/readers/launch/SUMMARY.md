# When the formula costs more than the arithmetic

A delivery planner has a small rule. Take the number of boxes needed each morning, multiply it by that day's price and add up a long schedule. With whole boxes the count rounds up. The price may rise as the schedule progresses. A direct loop visits each day. An exact arithmetic method can sum the entire schedule from a few coefficients. The remaining question is what it costs to get there from the formula the planner actually wrote.

## The cost of reading the question

The first version could already reduce the calculation to a small number of integer operations. For a typed input, the caller supplied the slope, intercept, divisor, length and ten weights. For a formula, the program first imported Python's syntax tools, built a tree, checked its shape and collected those same numbers. A general reader makes sense when the language is large. Here the accepted expressions are deliberately small.

The new path reads tokens and builds a polynomial as it goes. A term has two exponents, one for the position and one for the rounded quantity. Four times the total degree plus the second exponent identifies each permitted term. Adding two such codes gives the product code. A product of degree four or more crosses the limit immediately. This makes the common arithmetic cheap without allocating a general syntax tree.

The details still matter. A negative sign and a power bind in a particular order. Dividing twice can change the result. Two appearances of the rounded quantity must describe the same line, although a change of units can multiply the numerator and denominator by the same positive factor. A zero multiplier can erase a charge but cannot excuse an invalid expression. Even a schedule of length zero must pass the checks.

## Let the reader decline

We compared 24 methods that could either produce the full typed input or hand the original text to the general reader. The initial selection used 72 jobs. On another 144 formulas the original reader took 2.546 and 2.668 times as long as the selected one. Those figures covered translation only. They left out imports, the arithmetic and the final answer.

We also checked agreement on 20,321 examples across six Python versions. The shortcut handled 7,264 directly. The general reader accepted 124 more. The remaining 12,933 were rejected. We compared the complete arguments on success and the exception class on rejection. Matching a finite collection of examples is useful evidence. It cannot rule out every possible discrepancy.

## Start the clock before launch

The next comparison used the public calculation in two versions of the package. Both received the same formula and dictionary. In a running interpreter the previous version took 2.287 and 2.385 times as long on 48 ordinary formulas. Starting a new process changed the result again. With empty bytecode directories, average times fell from 90.7 to 51.5 milliseconds on Python 3.13 and from 47.5 to 41.6 milliseconds on Python 3.15.

With prepared bytecode the ratios fell to 1.249 and 1.089. Files could be in system memory in either test. The launch clock included reading input, importing code, validating the formula, calculating the charge, printing the answer and exiting. It excluded installation. Each pass used the same Apple Silicon Mac. The figures describe a particular mix of short and long inputs.

The cost of missing is visible too. Putting parentheses around the entire sum sent 24 controls to the original reader. Trying both steps added about 15 to 17 percent in memory. If a program has already worked out the ten weights, passing them directly still saves the whole translation step.

An eight-position order and one with 200,000 positions each need to be read once. The same fixed cost can dominate a small job and disappear inside a more expensive calculation.

[Complete measurements](RESULTS.md) · [Reader comparison](../RESULTS.md) · [Input rules](../../../../../../docs/rounded.md)
