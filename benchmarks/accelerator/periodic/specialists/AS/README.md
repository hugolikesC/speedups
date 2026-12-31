# Count services and holds across a repeating roster

The seven fields are kit and inspection counts, their total ages, releases, released tray-days and labor minutes. Each cell empties its opening buffer except on one changeover per roster. Changeovers are nonadjacent even across the boundary.

Sum receipts, incoming ages and setup costs by weighting roster positions by their occurrence counts. Assembly holds yesterday’s receipts. Inspection holds the delivery from two days earlier, plus one older batch if assembly stopped then. Replace missing deliveries before day zero with the actual opening balances. The same rules recover both final buffers from at most four recent days.

Opening kits plus receipts minus closing kits gives assemblies. Opening inspection stock plus assemblies minus closing inspection stock gives releases. Each service or hold adds one tray-day. Add these to opening and incoming ages, then subtract closing ages to recover released tray-days. Fixed service rates determine labor.

These identities preserve signs for arbitrary starting vectors. The calculation reads at most one roster and uses constant extra space. Consecutive shutdowns or varying service rates would invalidate the formulas.
