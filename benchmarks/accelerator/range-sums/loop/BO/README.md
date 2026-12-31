# Checking cafe punch-card balances

A cafe tests its register by adding the displayed discount in cents across every legal card pattern. Each drink earns a regular or specialty punch. A specialty drink also allows up to two pastry punches. The card redeems on drink n, so active cards have fewer than n drinks. A zero threshold disables the card. Different purchase orders with identical counts represent one pattern.

For s specialty drinks the pastry count runs from zero through 2s and averages s. At d total drinks, summing over s gives d(d+1)(2d+1)/6 regular punches and d(d+1)(4d+5)/6 punches of each other kind. Summing these cubics through n−1 gives the specialist’s formula. It uses a fixed number of integer operations.

The check counts even and odd pastry totals separately. Synthetic prices cover 64 reward combinations. Very large cards test arithmetic. Forecasting actual discounts would require customer frequencies for each pattern.
