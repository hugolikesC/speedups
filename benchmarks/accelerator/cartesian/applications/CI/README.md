# Weekly parcel collection distances

A delivery planner wants a baseline for comparing locker and counter locations. One table describes neighborhood blocks and the other describes collection counters, roughly one per eight blocks. Each row gives two local coordinates in meters and daily parcel counts or available slots for weekdays and weekends.

For every block and counter, multiply squared straight-line distance by the number of possible parcel and slot pairings on each day. Sum across five weekdays and two weekend days. Dividing by the weekly pairing count would give mean squared distance in square meters.

Residential districts follow a corridor or surround a business center. Downtown demand drops on weekends and some counters close. The model omits roads, individual assignments and competition for slots.
