# Signed weights at half-open boundaries

These twelve cases test counts and weight sums over a position range and a key range. Both ranges exclude the upper endpoint. The smallest signed 32-bit key can match. The largest key can never match because every permitted upper bound is at most 2,147,483,647.

Two rows at the smallest key carry weights 2,147,483,647 and 1. Selecting both must return a count of two and a sum of 2,147,483,648. Another case reaches −2⁴³ with 4,096 rows. Narrow accumulators can also hide errors when large contributions cancel.

Run `python3 -IBS -bb check.py` to check input constraints, repeatability and selected answers. The mirrored case checks that opposite halves cancel exactly while their counts add, even with an excluded row between them.
