# Library holds across two inventory snapshots

A library network reviews the same hold queue against two days of available stock. Each hold accepts any edition of its requested work. Match editions to physical copies, then match each copy’s lending branch to its scheduled courier departures. All branches use a common hub.

Group by pickup branch. The count covers every hold, copy and departure combination possible on either day. Copy weights are one for newly available stock, minus one for withdrawn stock and zero for unchanged stock. A hold weighs one or two according to priority. The weighted total measures the change in priority-weighted options.

Demand mixes uniform title selection with selection proportional to stock. A work has at most 24 copies across three editions. Each lender has at most five departures, bounding choices at 120 per hold. Options compete for copies. The model ignores queue order, van capacity and delivery times.
