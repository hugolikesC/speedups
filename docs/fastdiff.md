# Finding an exact replacement window

`bounds(old, new)` returns four offsets `a, b, p, q`. Replace `old[a:b]` with `new[p:q]` to obtain the new value. The function first takes the longest equal prefix and then the longest disjoint equal suffix. There may be other equally valid alignments on repeated data.

~~~python
from speedups.fastdiff import bounds

old, new = "sky blue", "sky dark blue"
a, b, p, q = bounds(old, new)
assert (a, b, p, q) == (4, 4, 4, 9)
assert old[:a] + new[p:q] + old[b:] == new
assert bounds(b"aaa", b"aa") == (2, 3, 2, 2)
assert bounds("aβ中z", "aβλz") == (2, 3, 2, 3)
~~~

Both inputs must be plain bytes or both plain strings. Text offsets count Unicode code points. No normalization takes place. The optional four positional offsets in `bounds(old, new, i, j, r, s)` restrict comparison to the half-open windows `old[i:j]` and `new[r:s]`. Offsets in the result still refer to the originals. Only the two windows are related by that replacement. The prefix can consume the entire shorter window.

The portable implementation probes increasingly large fragments, then narrows a mismatch. The optional native implementation compares the stored units directly and handles strings whose internal representations have different widths. Both also offer `peel`, the coarser power-of-two cuts for the word planner. Use `bounds` for the maximal prefix and suffix.

~~~python
from speedups import fastdiff

path = fastdiff.build("diff-build")
native = fastdiff.load(path)
assert native.bounds(old, new) == (a, b, p, q)
~~~

Use an empty directory and trusted binaries built for the current CPython on Linux or macOS. This requires Python headers, a C11 compiler and the regular GIL build. Installation and imports perform no compilation. See the [differential tests](../tests/test_fastdiff.py) for unequal windows, mixed Unicode widths and invalid offsets. [Word ranking](fastwords.md) shows how to extend the returned offsets to a safe token boundary before updating a second index.
