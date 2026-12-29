# Gather final answers once

For rolls identified by colour and width, different colours can need the same number of strips. The two stages can share work independently.

At each stage, short sequences use an exact dictionary. Longer sequences sample both ends and positions spaced roughly the square root of the length apart. A sampled repeat triggers a full dictionary in first-occurrence order. Only exact key matches share work. Verified constant sequences need one answer repeated across the output.

If both tables are useful, the raw table takes its answers directly from the prepared table. One gather restores input order. Repeated keys share references to immutable answers, so a large result can be constructed once. Storage is linear.

Distinct keys still cost sampling and a prepared tuple. If sampled positions are all distinct while every unsampled position shares one key, the method can rebuild the same large answer repeatedly.
