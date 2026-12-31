# Balance across parcel carriage loading options

A synthetic fleet study pairs one front lot and one rear lot in a carriage. Each carriage row gives separate front and rear allowances in kilograms, the empty carriage's signed mass moment in kilogram-centimetres and the number of identical vehicles. Positive moments point forward.

Each lot records kilograms, distance from the midpoint in centimetres, their product and the number of observations. A lot exactly at its bay allowance qualifies. Each eligible pair adds its front moment and subtracts its rear moment from the empty bias.

The query sums squared net moments across all vehicles and observed lot combinations. Squaring keeps opposite imbalances from cancelling. The result grows with the number of options. It assumes independent lots and fixed positions, omits dynamic forces and cannot certify a loading plan.
