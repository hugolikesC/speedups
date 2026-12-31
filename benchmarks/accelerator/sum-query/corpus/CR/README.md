# How often do incoming links land in the same directory?

Treat documents in the same immediate directory as neighbours. For each ordered pair of documents there, multiply their incoming link counts. The sum counts ordered pairs of links whose destinations share a directory. It includes pairs landing on the same document and allows choosing the same link twice. With one nonempty link population, dividing by the square of the link count gives the probability of a shared directory under independent uniform draws.

The reference groups incoming counts by directory on the smaller side. Each row on the other side multiplies its count by the matching total. If both names refer to the very same tuple, squaring each directory total suffices. The calculation preserves duplicate rows and takes expected linear time.
