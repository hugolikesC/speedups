# Shipping quotes across routes and fuel scenarios

A dispatcher prices every package on every route under each fuel scenario. The model generates one route per four packages and one fuel profile per sixteen, rounding up. Each kilogram and each five-litre block contributes one load point. Handling, credit and dispatch charges use cents. Distance rates use thousandths of a cent per point per kilometre.

City and highway distances have different fuel consumption in millilitres per kilometre. The package bears its share of the difference between pump and reference prices in cents per litre, assuming a van carries 1,000 points.

The result sums hypothetical quotes in millionths of a cent before rounding. Scenarios have equal weight. The model ignores capacity conflicts and taxes.
