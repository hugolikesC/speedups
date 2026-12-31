# Booking trucks for concert equipment

A tour coordinator compares round-trip transport quotes from a common warehouse. Each of n manifests specifies a venue, packed kilograms, one-way kilometres and a budget in cents.

Each truck lists payload in kilograms, rental fleet, fixed hire in cents and cents per kilometre. Its payload must cover the load. Choose a driver from that fleet and an unloading crew at the destination. Driver quotes give fleet, shift hours, cents per hour and cents per kilometre. Crew quotes give venue, headcount, hours and cents per person-hour.

Subtract hire, driver wages, both mileage charges for the round trip and unloading wages from the budget. Negative margins indicate overruns. Each venue receives a booking count and summed margin in cents. Their quotient weights each feasible booking equally, including distinct trucks at identical rates.

The model assumes sufficient space and compatible schedules. It evaluates each enquiry independently, so it cannot detect simultaneous demands on a truck.
