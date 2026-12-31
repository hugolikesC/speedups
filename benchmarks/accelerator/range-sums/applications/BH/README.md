# Ragged edges in a three-line stock list

A catalogue editor previews a growing list of fixed-width stock codes in a monospaced font. A label precedes the first code. Each new code creates another prefix to preview. The diagnostic sums the raggedness of every way to wrap each prefix into three nonempty lines. Its units are squared character columns.

The outer index marks the last code in the prefix. Two earlier indices mark the last codes on lines two and one. Each code takes its own width plus a separating space, with the final space omitted on every line. The cost squares the difference between adjacent line widths and adds both squares.

The total supplies the numerator for a mean score over candidates. It ignores maximum line width, proportional fonts and hyphenation. Choosing the best wrap requires a separate comparison.
