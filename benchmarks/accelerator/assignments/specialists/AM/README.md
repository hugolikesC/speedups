# Counting alternating seat rows in pairs

The auditorium plan places the current row before widening either wing. The two increments then exchange sides. After two rows each wing has gained their sum, and the increments are back in their original positions.

Write the requested row count as 2m + e, with e equal to zero or one. Consider one wing with opening width w, first increment a and combined increment s. Pair j, counting from zero, contributes widths w + js and w + js + a. Across m pairs the seats added are 2mw + ma + m(m − 1)s. An unmatched row contributes w + ms. Both wings therefore share the term ms(m − 1 + e).

Add these counts to the opening totals. The next width is w + ms + ea. Exchange the increments only when e is one.

The formula uses a fixed number of integer operations and storage slots. Totals grow at most quadratically. Signed inputs work algebraically, even when a negative width has no physical meaning. Obstructions, capacity limits and changes to the alternating pattern require a different model.
