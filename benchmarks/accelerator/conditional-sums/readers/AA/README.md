# Reading a conditional sum without executing it

The reader separates punctuation with string replacements and splits on whitespace. It uses no imports or cached grammar. Recursive descent handles parenthesized groups and alternatives. Within each expression, the reader builds products before folding additions and subtractions from left to right. Reading a complete expression after each else preserves the right association of chained alternatives.

The fixed quadratic places its three coefficient names at known token positions. Extra parentheses can shift them, so a fallback collects the three names in source order. Both paths substitute current parameter values and retain both branches, including for an empty range.

The passes take linear work in source length assuming ordinary dictionary lookups. The reader relies on the promised grammar and nesting bounds. It provides no diagnostics for malformed input.
