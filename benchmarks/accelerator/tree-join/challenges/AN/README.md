# When unrelated columns contain the same numbers

Only the column pair on each tree edge defines a match. One example agrees in every corresponding key position but fails the required comparison across positions. Another has two valid copies and a tempting false match.

The sibling cases distinguish sharing a parent key from sharing a child column number. In two chains, every middle column has the same values in both examples. Swapping which keys occur together changes the result. Identical grandchild tables still allow independent row choices.

The checker enumerates all eight examples, compares them with hand calculations and verifies that a specific mistaken equality changes each answer.
