# Pricing a run of exhibition stands

The solver reads dimensions and prices from the order. Let A be the first panel's area and B the sum of its dimensions in tile units. Panel x occupies A + Bx + x² tiles. Summing the three terms gives six times the area of the first t panels as t times the quantity 6A + (t − 1)(3B + 2t − 1). Charge every tile at the two-face rate and subtract the extra charge on the wall prefix. Divide once by six.

The frame polynomial starts negative and increases. If the last panel exceeds the limit, an integer square root gives the floor of the positive root. Adding one counts all standard frames, including exact equality at the limit. Nonempty orders pay one proof fee.

The calculation uses a fixed number of integer operations for this layout. Checks compare small orders with direct pricing and large ones with binary searches and finite differences.
