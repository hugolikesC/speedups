# Reading a conditional sum without running it

The reader asks Python for a syntax tree, then goes straight to the expression yielded by the generator. Python determines precedence, grouping and the association of nested alternatives. A small recursive walk translates arithmetic operators, substitutes integer parameters and retains the index as a name. A minus on a decimal literal becomes part of its integer value.

Each comparison has a prescribed quadratic form. The reader follows the multiplication and addition branches to the three coefficient names directly, allowing parentheses around either pair of terms. It preserves both alternatives even for constant comparisons and empty ranges.

Parsing still constructs the full syntax tree on every call. Translation visits each output node once and uses stack space proportional to expression depth. The reader assumes validated input and performs no independent grammar or range checks.
