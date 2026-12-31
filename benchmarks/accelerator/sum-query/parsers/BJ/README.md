# Binding loop names before reading arithmetic

The reader accepts one trusted ASCII sum comprehension of at most 1,024 characters. It locates the first loop, skipping names that end in `for` before a subscript. Splitting later clauses also handles a closing bracket immediately followed by the next loop. Each binding gets a table index. A comparison with the newest row on the left swaps fields and reverses its direction. An independent loop gets the standard wildcard edge.

The arithmetic pass resolves fields directly through those bindings. Each parenthesis level holds a pending addition or subtraction and a pending product. Products reduce as soon as a factor arrives. Sums reduce before the next additive operator or closing parenthesis. This preserves left association and the exact placement of zero and negative literals.

Both passes avoid building a full token list. The reader never executes input text or caches results. It assumes the supplied grammar and bounds, so diagnostics for malformed text are limited.
