# Bike and dock choices across station occupancy samples

A bike service compares ride requests with historical station readings.
Each ride row gives pickup and return station time slots, the number of
requests and trip minutes. The slots already identify the relevant time
bands. Duration provides context.

For each request, pair every matching pickup scan with every matching
return scan. Each scan reports parked bikes and station capacity. Separate
ledgers identify reservations and maintenance holds by scan ID. Exclude
those bikes at pickup and those empty docks at return.

The sum counts choices of one rider request, one available bike and one
available dock across the sampled scenarios. Each observed pair of scans
counts separately. The two samples may come from different days. Requests
can share options, so this total cannot tell dispatchers how many trips
can run simultaneously.
