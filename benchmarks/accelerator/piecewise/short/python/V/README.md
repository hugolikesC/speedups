# Conditional totals over short position tuples

Slice a fixed tuple of sixteen indices to the requested length. Each tree
node receives just the positions that reach it. A comparison produces a
Boolean mask. Uniform masks select one branch directly. Mixed masks split
the tuple, preserving order within each branch. A constant branch needs
only its count when computing a total.

Addition, subtraction and multiplication by a literal work directly on
subtotals. Other products need corresponding values at each position.
Those subtrees stream arithmetic through map and use masks to restore
the original order before multiplication.

This assumes valid integer trees and lengths from zero through sixteen.
Mask scans, tuple allocation and ordered merges can outweigh the saved
interpreter calls on tiny inputs.
