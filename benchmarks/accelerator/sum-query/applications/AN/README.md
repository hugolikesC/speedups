# Usable crate capacity over a moving route

A moving company wants to compare the packing capacity carried on different routes. Each manifest line identifies a move, a crate model, the number of crates in one lot and a lining type. The model supplies the internal dimensions in centimetres. The lining specifies the padding on each of two ends, two sides and two horizontal faces.

Subtract twice each thickness from its corresponding dimension. Multiply the three remaining dimensions by the crate count and the kilometres travelled on each leg. Summing across all matching lots and legs gives cubic centimetres times kilometres. Dividing by one million converts the result to cubic metres times kilometres.

All lots stay aboard for the entire move. The model assumes rectangular interiors and uniform padding. It leaves out partial unloading, empty return journeys and gaps between packed items.
