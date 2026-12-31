# Warehouse floor capacity and overtime

A warehouse marks out two square metres per pallet. The regular crew can stage one full floor of deliveries each day. After the floor clears, a second crew unloads any overflow up to a booking limit. Each day with overflow incurs a callout plus a fixed number of paid minutes per extra pallet. A negotiated overtime rate starts partway through the campaign.

The first day starts below capacity. Planned arrivals grow by two or four more pallets each successive day than the previous increase. On day x the cumulative increase is therefore a growth factor times x(x + 1). The loop updates the excess and its daily increase until bookings reach the cap.

The result is the campaign budget in cents. Unbooked pallets do not carry over. Long horizons exercise arithmetic. Run `python3 -IBS -bb check.py` for literal comparisons and sampled daily costs.
