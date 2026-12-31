# Buying butter for bakery subscriptions

A bakery wants to estimate next week’s butter requirement using its recent product mix. Each subscription specifies a box count and quantities of pastries, buns and biscuits per box. Each product history records whole grams of butter per piece in three stages, followed by the number of pieces baked. The stages cover dough, layers or filling, and finishing. Larger pastries occupy more tray space and often yield fewer pieces.

The calculation considers every combination of one subscription and one run from each history. Multiplying by all three yields weights the recipes by pieces produced. To obtain expected grams for the entire order book, divide the returned sum by the product of the three histories’ total yields.

The estimate assumes independent product choices and a stable recipe mix. It excludes spoilage and purchasing reserves.
