# Waiting between island connections

A mainland coach feeds a ferry to a hub. A smaller launch continues to an island where a shuttle meets it. The timetable advertises groups of arriving and departing boats as connecting services. Each group has a unique number across service dates. Matching group numbers allow several ferries to connect to several launches. The two land transfers use individual sailing identifiers.

For each itinerary the query adds the three waiting intervals after subtracting the walks at both ends and a ten-minute interchange allowance at the hub. Times are minutes after midnight. The total measures spare minutes across all advertised itineraries, counting each route combination once.

The synthetic timetable assumes punctual services and sufficient seats. Extra time at one pier cannot rescue a missed connection elsewhere. The sum gives equal weight to quiet and popular routes.
