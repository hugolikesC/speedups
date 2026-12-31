# Reversing requests with canceling weights

Each of six datasets comes with a request batch and its exact reverse.
The answers must reverse too, including repeated requests. A method that
groups requests by endpoint can return plausible totals while putting
the counts in the wrong positions.

For example, two rows at key zero carry weights 7 and −7. The key range
[1, 2) selects nothing. The adjacent request for [0, 1) selects both.
Their answers are (0, 0) and (2, 0). A zero total alone cannot distinguish
them.

Other cases include reversed bounds, extreme signed keys, zero weights
and nested ranges. The larger datasets separate opposite weights across
two halves or shift a window by one row before repeating it.
