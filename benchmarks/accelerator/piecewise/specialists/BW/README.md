# Byte-days at two index capacity changes

Let A be the first batch and H half the daily increase. Day x ends
with (x+1)(A+Hx) events. Summing before day t gives
t(t+1)(3A+2H(t−1))/6 event-days. The calculation keeps the factor of
six until the final division.

The migration quadratic gives two inclusive endpoints. Prefix differences
charge the extra copy between them. Since event counts are positive,
clipping a prefix between the two cumulative totals also gives its overlap
with migration.

Each width test has positive quadratic and linear coefficients. The narrow
width applies while (2ax+b)² is strictly below the discriminant. Taking the
integer square root of the discriminant minus one includes exact capacity
hits in the wider tier. Each promotion adds the width difference to the
remaining event-days, including any extra copies.

The formula assumes this growing log and its two ordered promotions. It
uses at most three square roots regardless of the horizon.
