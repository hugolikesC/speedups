# Short totals with an explicit stack

The solver visits a tree once for up to sixteen indices. Each pending task carries its active indices and a signed multiplier. Addition, subtraction and constant factors pass that multiplier to their children. A conditional partitions the indices and skips empty branches. Integer strict and inclusive comparisons differ by one, even at exact quadratic roots.

A zero multiplier marks a request for individual values inside a product. Here both operands must agree on index order. A second stack holds scalars and lazy arithmetic iterators. Split branches merge in their original order before multiplication.

The solver assumes valid immutable inputs. Masks, temporary tuples and iterator setup still cost work. It makes no provision for longer ranges.
