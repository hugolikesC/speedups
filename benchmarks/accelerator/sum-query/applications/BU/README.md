# Passenger waiting time during train platform changeovers

A timetable planner compares scheduled buffers between successive trains using one platform. Each changeover records a boarding reset time, the departing service family, a buffer in seconds and a weekly run count. Historical platform release delays are grouped into bands with observation frequencies.

A delay exactly equal to the buffer costs no waiting time. A larger delay holds the departing passengers for the excess plus the time to restart boarding. Each service family links to passenger manifests. Each manifest links to individual carriages, whose seated and standing passengers both count.

The result is total passenger-seconds across every pairing of historical delays and matching load observations, weighted by their frequencies and scheduled runs. Estimating a weekly average requires normalizing those frequencies by service. The model treats the observations as independent and ignores downstream delays and platform reassignment.
