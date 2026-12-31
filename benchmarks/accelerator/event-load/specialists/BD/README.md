# Counting project desk demand by workweek

A full workday has 32 slots. Team and reviewer boundaries fall on multiples of four. A remote release can halve a booking, so every change on a complete day still occurs on an even boundary. The final shortened day may have odd endpoints.

For short calendars the solver accumulates slot differences directly. Between two and twelve slots per entry it combines adjacent slots on complete days, doubles their histogram counts and continues at single-slot resolution through the partial day.

On longer calendars each booking belongs to one five-day week. Combining changes at equal times and sorting within each occupied week counts every positive-load gap once. The remaining duration gives zero demand, including fully cancelled bookings and empty weeks.

Storage is linear in entries. With expected constant-time dictionary operations, each week has at most 161 boundary positions to sort. Only the resulting demand levels require a global sort.
