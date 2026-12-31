# Rain shelter reservations at an outdoor market

Market organizers count the minutes spent at each level of demand for covered seating. A positive entry reserves seats from its start minute up to the exclusive end. A negative entry releases seats. Zero demand includes gaps between showers and time when all reservations have been canceled.

A forecast groups several parties around one expected shower. Advance bookings align to five-minute boundaries. Walk-ins arrive during the first few minutes of rain and choose stays of five to twenty-five minutes. Each party may cancel, leave early when the shower clears or extend some seats beyond the original booking. Changes follow the original requests in the ledger, and a release cannot exceed its reservation.

The model measures requests without enforcing a seating limit or counting actual arrivals. Forecasts are synthetic and can overlap. The direct difference array scans each minute and suits short reporting windows.
