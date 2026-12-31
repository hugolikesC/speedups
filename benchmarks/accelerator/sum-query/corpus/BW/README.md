# Comparing heading coverage across folders

A documentation audit asks how much heading density varies between documents in different direct folders. For documents with h and k headings over n and m lines, the score adds the square of `h*m - k*n`. For example, one heading in four lines and two in six contribute four. Equal densities contribute zero. The calculation needs no division, even for empty documents.

The total has units of headings squared times lines squared. Longer documents carry more weight. Comparing a snapshot with itself counts each eligible pair in both directions.

The specialist sums `h*h`, `n*n` and `h*n` globally and per folder on the smaller input. For each row of the other input it subtracts the matching folder's sums before evaluating the expanded square. Equal inputs reuse the same sums on both sides.
