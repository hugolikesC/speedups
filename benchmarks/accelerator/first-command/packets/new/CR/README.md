# Collecting unclaimed parcels from lockers

A dispatcher plans a district sweep. Four calculations share the district's locker counts, stop manifest and prices. Their order varies by district, so even a partial batch can mix different requests.

The invoice matches stops to zone tariffs. It totals cents charged per locker bank, standard parcel and bulky parcel. A second calculation considers every feasible ordering of expiry, dispatch and arrival in half-hour slots. It sums callout, storage and courier costs in cents across alternatives, giving the numerator for an average.

Daily updates shift waiting parcels through age groups and accumulate uncollected returns. Pickup quotas fit even the smallest intake. Route queries report the next stop and elapsed seconds after a requested number of visits, including handling and onward travel.

The model assumes repeating intake schedules and fixed travel times. Temporary stops on the first sweep drop out of later rounds.
