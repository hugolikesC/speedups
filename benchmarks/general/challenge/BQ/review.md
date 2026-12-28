# Repeated byte frames with an isolated exception

A useful transfer is to reductions where a repeated block has a compact
summary. The competitor combines the two motion edges and corrects the
position weights for the removed samples. For text it tests the region
between the first and last LF, so a verified unit ends on a line boundary.
For a histogram, order is irrelevant. After a template mismatch it locates
the first bad tile by bisection and verifies the remaining suffix. One
exception can be counted with the borders. A second forces a full count.

The main risk is **the cost of proving repetition**. The original method
compares a shifted view without expanding a template. This competitor can
allocate a frame-sized template and repeat comparisons before falling back
to native reductions. A false early signature match, uneven margins or
several damaged tiles may erase the benefit. The histogram shortcut cannot
be used unchanged for cumulative motion or line state.

Run `python3 -B check.py path/to/trial.py` with Python 3.10 or later.
