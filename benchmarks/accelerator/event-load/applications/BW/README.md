# Seat demand across a community bus network

The booking office wants to know how long each number of seats is requested across all buses. Each record adds a party's seats from boarding until alighting. An amendment subtracts cancelled seats over the same interval. Most remaining parties also book the reverse journey.

The service day runs from six in the morning to ten at night. Work trips, market visits and evening classes have different departure and return windows. Each run carries several parties along five to nine legs. Riders share stop times and often travel to the terminal. One tick represents the day divided by the horizon. Stop times round to the nearest boundary, so short trips can disappear at coarse resolutions. A zero horizon has no observations.

The histogram describes requested seats. It cannot reveal overloads on individual buses. The direct calculation stores one change per boundary and suits short timelines.
