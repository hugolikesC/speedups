# Comparing delivery surcharges by distance

A fleet compares rate cards on one manifest. Each card has a free radius, a standard mileage rate, a costlier outer band and a cheaper final band. Rules list the boundary in kilometres, the rate change in cents per van-kilometre, a crossing fee in cents per van and the card number.

A trip activates a rule only beyond its boundary. Multiply the rate change by the excess kilometres. The negative final change reduces the price of later kilometres while leaving earlier charges intact.

Trips list account, whole kilometres, depot and vans. The depot adds fuel points to its mileage percentage. Volume and promotional discounts add together before reducing mileage charges. Crossing fees use a separate dispatch percentage and contractual waiver.

Each card reports the number of rule activations and total surcharge in ten-thousandths of a cent before rounding. Repeat trips count separately. Vans multiply charges only. Cards with no activations are omitted.
