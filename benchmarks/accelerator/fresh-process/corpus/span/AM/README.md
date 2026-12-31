# Sizing nearby document downloads

A documentation reader can estimate the cost of prefetching neighboring pages as someone moves through a path-sorted file list. Each value is the length of the original Markdown in bytes, capped at 2,147,483,647. An empty file contributes zero.

Start with the current document and up to eight neighbors on either side. Extend the window to include directly linked documents in the same folder up to 32 positions away. A contiguous download also includes intervening files. The initial window can cross folder boundaries.

Identical windows appear once in first-visit order. Above 1,024 distinct windows, sample evenly across that order, keeping both ends. Each answer gives the minimum, maximum and total file sizes in bytes for one window. These figures exclude separate images, compression, caching and transfer overhead.
