# Scheduled racing distance across cycling circuits

A cycling event series wants the total distance riders are scheduled to cover under race timing. The route book divides each circuit into ordered sectors. A sector row records its circuit code, total metres, neutralised metres and position within the lap. A start wave records its circuit code, registered riders, withdrawals and scheduled laps.

Each wave traverses every sector of its circuit on each lap. Subtracting withdrawals gives the expected riders. Subtracting neutralised distance removes stretches where the race clock stops. The result is in rider-metres. Ten riders covering two timed laps of 900 metres contribute 18,000 rider-metres.

The synthetic archive varies wave and sector counts independently while keeping both tables equally long. Each circuit has one fixed layout. The estimate assumes every remaining rider completes all scheduled laps and excludes warm-ups and detours.
