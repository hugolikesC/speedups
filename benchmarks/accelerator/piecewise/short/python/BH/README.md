# Constant charges over short ranges

The solver accepts valid integer trees and lengths from zero through sixteen. It represents a uniform charge by one integer. For a quadratic condition, the endpoints and the integer nearest the vertex inside the range determine both extrema. A uniform decision skips the unused branch. If the extrema straddle zero, an equality test still checks for integer roots.

Varying charges use short lists. After selection or arithmetic, a list whose entries agree becomes a scalar again. This catches cancellations before further products. A mixed condition can require both branches over the full range, even when only one index needs the second branch. List construction and uniformity checks can outweigh the saved work on tiny inputs.
