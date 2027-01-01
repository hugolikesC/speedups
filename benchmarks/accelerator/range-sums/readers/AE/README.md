# Reading range totals without startup imports

The reader splits at the required spaces around each for keyword. Longer identifiers such as before or for2 stay intact. Range stops contain no grouped expressions, so the first closing parenthesis ends each stop. Adding terms into the offset or the appropriate index column handles reordered terms and repeated indices. Each new index enters the local symbol table only after its stop is read.

For the body, a stack saves unfinished expressions at parentheses. Products attach as soon as a factor arrives. The next additive operator closes the previous sum, preserving left associativity. A minus where an operand is required consumes a decimal literal. Zero remains distinct from a missing operand.

The reader imports nothing and retains no plans. Splitting creates temporary strings and relies on valid input. The checks independently probe stop values and compare expression trees with Python syntax.
