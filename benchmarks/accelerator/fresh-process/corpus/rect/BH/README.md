# Documentation volume by link density

Each result counts pages and sums their UTF-8 bytes in a directory subtree and density band. This helps locate large sections with few links to other project pages. Each page counts distinct outgoing Markdown destinations, excluding itself. Divide destinations per byte by the corpus rate, using at least one byte in either denominator. Store the percentage rounded down, reserving zero for unlinked pages and clipping positive scores to 1 through 2,147,483,646. Byte weights stop at 2,147,483,647.

Each subtree gets four bands in order. They cover no outgoing destinations, below half the corpus rate, half to under twice, and at least twice. Identical spans collapse. Keep the 256 largest spans by page count, including the whole corpus, breaking ties by earliest path. Density cannot establish link quality.
