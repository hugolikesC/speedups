# Revisit reuse decisions throughout a batch

A packing list can contain distinct order lines such as A/13, B/0, C/12, D/25 and E/13. The first step reads the piece count after the slash. The second works out how many boxes of twelve to supply. The ordered answer is 2, 0, 1, 3, 2. The first and last lines share a calculation even though they describe separate orders.

This mapper always prepares each item. It spends its lookup space only on intermediate values. Empty and singleton batches need no map objects. Other batches shorter than 16 positions use nested maps without a dictionary.

Longer batches start by indexing 16 results. A hit doubles the next indexed window up to 256 positions. After a window without hits, the mapper runs up to 48 positions directly and looks again. It keeps the last 16 positions indexed. A run of new values at the beginning therefore cannot disable reuse for the rest of the job.

Separate dictionaries for exact int, str and bytes keep unlike keys apart. Each key points to an earlier position in the output list. Position zero is valid, and a missing position is distinct from any possible output, including None, False or an unhashable object. Other intermediate types go straight to the second callback. No input object needs to be inspected.

The dictionaries are cleared together on a new miss at 4096 stored keys. Temporary tuple slices span at most one window, and output storage grows with the batch. All lookup state belongs to one call.

Both paths finish a position before preparing the next. A prematurely exhausted map is detected by checking the number of completed positions before continuing. Callback StopIteration becomes RuntimeError, and other callback errors propagate.

The short packing example takes the direct path. In a longer list the indexed windows can share the box calculation. Repetitions confined to a direct interval may go unnoticed. Expensive preparation, cheap final steps, long keys, hash collisions or a changing set of distinct values can make direct mapping preferable.
