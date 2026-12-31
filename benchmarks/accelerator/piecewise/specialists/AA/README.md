# Locating the mileage credit on return trips

Let p be twice the first site's distance in kilometres minus one. The first k trips cover k(k + p) kilometres. This increases strictly, and every nonempty generated itinerary reaches its positive target T.

The last prefix below T covers at most T − 1 kilometres. Completing the square gives its length by subtracting p from the integer square root of p² + 4(T − 1), then rounding the quotient by two down. The next trip earns the credit and still pays the regular rate.

Charge every trip its dispatch fee and all kilometres at the reduced rate. Add the rate difference on mileage through the credited trip and subtract the credit once. An empty itinerary costs zero.

This fixed tariff needs one integer square root and constant extra storage. Checks compare short loops and independently search both guards, summing costs from interval endpoints even at 10¹⁵ trips.
