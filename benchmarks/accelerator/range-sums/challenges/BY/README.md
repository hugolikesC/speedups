# Counting choices in nested ranges

Each case asks for one exact integer sum. Five strictly decreasing positions select a subset in a unique order. Allowing ties changes the count. Adding successive offsets makes the positions distinct again. Products of decreasing factors count labelled choices below the smallest position or inside gaps.

Two branches sharing an outer limit can select some of the same positions. Counting by union size preserves those overlaps. Another case counts triples drawn from trays of eight and two fixed slots. The remaining cases exercise a shifted inner limit, cancellation at a negative endpoint and a final loop that is always empty.

Seven cases have a large constant. The checker replaces it with small integers and runs the loops literally. Each summation raises polynomial degree by at most one. Exact interpolation recovers the large answer and predicts an extra small example withheld from the interpolation.
