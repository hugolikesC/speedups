# Grouping parking changes by their source minute

The multiplex schedules one 1,440-minute day per 540 records, rounding up. Vehicle arrivals and borrowed capacity ending both raise demand and round down. Departures and the start of borrowed capacity lower demand and round up.

Divide the horizon by the source minute count and round down. Subtract one for opposite rounding directions. This gives a lower bound on tick separation between distinct source minutes. A power-of-two bucket no wider than that bound can contain changes from only one minute. Two slots keep the original floor and ceiling timestamps in order.

The sweep credits elapsed time before applying each change, so ties add no duration. Short clocks use a difference array. Insufficient separation, more than sixteen slots per record, conflicting timestamps or reversed order trigger ordinary sorting. Storage is linear in records. Widely scattered bookings save little work when few timestamps repeat.
