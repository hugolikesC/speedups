# Dispatch costs and waiting penalties

A parcel depot schedules up to n dispatch waves. All parcels are present at opening. The first wave offers 8 to 24 spaces. Each subsequent wave adds two, four or six spaces as more loading stations open.

If parcels remain before a wave, the depot pays a dispatch fee and a price per reserved space, even when the last wave is only partly full. Each parcel still waiting afterward incurs a penalty in cents. The rate increases at a scheduled deadline. No further waves are booked once the queue clears.

With s initial spaces and 2g added each wave, the first k waves offer k times (s + g times (k − 1)) spaces. Two quadratic comparisons check the backlog before and after service. The direct loop instead removes each load from the queue.

The estimate assumes no new arrivals or cancellations. Large horizons exercise exact arithmetic beyond practical depot sizes.
