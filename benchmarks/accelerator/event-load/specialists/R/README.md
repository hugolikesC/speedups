# Ferry staffing by daily roster

The timetable splits assignments evenly across days, with at most 144 records each. The earliest possible duty begins at minute 308. Even eight long crossings finish crew duty by minute 1,383. Rounding boundaries down can make days touch but cannot reverse them.

Hold each closing change until the next assignment. If unloading ends when boarding starts, only the difference in crew counts matters. Combine other changes at equal times, including booking withdrawals. Sort the remaining timestamps within each day. Between changes, the current crew count earns the entire elapsed duration. Each day returns to zero, so the next interval also accounts for the overnight gap.

At most 288 timestamps per roster and bounded crew levels give expected linear work with dictionaries. If reordered assignments cross a processed boundary, the solver restarts with one global sort. Neither path scans individual ticks.
