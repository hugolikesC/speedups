# Bus routes, crowding and spare parts

A transit planner reviews which routes rely on parts in short supply when buses are crowded. Each scheduled departure records the number of buses, route, service window and vehicle family. Peak windows receive twice the scheduling weight. Routes usually keep one vehicle family, with occasional substitutions.

A departure joins to stop surveys by window and compatible parts by vehicle family. Each part joins to its stocking locations. A route’s count includes every combination of departure, survey, part and store. Its total sums the products of bus count, crowding level, part criticality and stock pressure. Shortages contribute positively and surpluses negatively. Zero contributions still count.

Each departure has one to five surveys, one to six parts and one to four stores per part. This bounds the count at 120 times the departures. The synthetic score assumes every store can serve every route and ignores delivery delays.
