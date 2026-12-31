# Rehearsal room changeovers

A music school checks how closely room readiness tracks the next reservation. It combines four independent surveys of departures, room layouts, reset crews and gaps between bookings. Every room can accommodate every layout. Repeated observations retain their frequency.

Departure records give seconds early or late relative to the scheduled end. Each remaining chair and music stand pair takes one crew interval to clear. Add that work to the departure offset and subtract the scheduled gap. A positive difference means musicians wait. A negative difference means the room sits idle.

The query squares this difference and weights it by the incoming ensemble size. Divide the total by the combined player count across all combinations for mean squared error in seconds squared. The score penalizes idle time and waiting equally. It ignores correlations between surveys and crew availability.
