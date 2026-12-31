# Fleet charges for inspection runs

A utility sends leased vans from a depot to successive sites one kilometre apart along a road. Each van returns with samples before the next dispatch. All vans share a mileage account. The invoice adds a fixed dispatch fee and a per-kilometre charge, both in cents.

The contract sets a target of 30 to 65 percent of planned mileage, rounded up to a whole kilometre. The first trip to reach or exceed that target costs the original rate and earns a fixed credit. The lower rate starts on the next trip. A credit can exceed the charge for a short trip.

With the first site d kilometres away, the first x trips cover x(2d + x − 1) kilometres. Comparing that total before and after each trip identifies the credit without retaining any history. The model excludes detours and cancellations. An empty itinerary costs zero. Very long routes test arithmetic limits.
