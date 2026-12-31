# Bakery delivery options at a wholesale depot

A bakery chain compares quotes for dry ingredients packed in 25 kg sacks. Each order line specifies a branch, ingredient, sack count and one-way road distance in kilometres. Ingredient bids include a price per kilogram, a bagging fee per sack and a picking fee per order.

Each option combines a matching bid, a truck with enough sack capacity and a loading slot whose clearance accommodates the truck height in centimetres. Larger trucks generally cost more per kilometre. Faster loading crews charge more per second.

The cost in cents includes goods, packing, picking, truck callout, round-trip mileage and crew time for setup and loading. Each branch receives the number of feasible options and their summed cost. Dividing by the count gives an average across options, with repeated quotes counted separately. The model assumes independent trips and ignores competition for trucks or loading slots.
