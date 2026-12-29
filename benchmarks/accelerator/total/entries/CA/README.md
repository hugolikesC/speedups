# Index the previous block when its keys recur

Each stage works on blocks of up to 2048 keys. Exact block repeats reuse the last reply. Uniform blocks repeat one answer. For other blocks a short prefix and spaced pairs of neighbors provide evidence of clusters.

Two sampled repeats can trigger a lookup. If two sampled keys recur across a boundary, the preceding direct block can supply a dictionary of completed answers without another callback. When a lookup fails, the stage collects distinct missing keys. If these exceed seven eighths of the block, it maps directly. Otherwise it computes just those answers and gathers results in input order.

Both tables start empty. Storage is at most linear. Three identical keys followed by entirely new ones in every block cause unnecessary grouping. For cheap operations, even the probes and temporary tuples can outweigh reuse.
