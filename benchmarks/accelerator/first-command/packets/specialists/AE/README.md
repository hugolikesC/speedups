# Ice rink reservation batches

The solver dispatches by operation and preserves job order. It assumes the four fixed formulas. Source strings stay inert.

Tariff codes are consecutive from one, so a booking needs one indexed lookup. For a lesson of length k there are n − k + 1 starts and k possible coached prefixes. Summing their lengths gives n(n+1)²(n+2)/12 ice blocks and n(n+1)(n+2)(n+3)/24 coaching blocks. One integer division gives the combined price in cents.

For sessions, each reservation advances one place per check-in. Only the last three shifts can leave bookings pending. Total demand minus pending bookings gives admissions. Subtracting admissions from cumulative capacity gives unused places. This assumes every arrival fits.

Extra rebooking sessions point strictly backward until reaching a numbered cycle. A prefix sum prices partial laps and division counts wraps. Short paths are followed directly. All temporary storage belongs to one call.
