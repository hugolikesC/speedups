# Pricing on-time parcel connections

A dispatcher compares ways to move presorted parcels from one warehouse through a shared terminal to one delivery area. Each parcel has a service tier, delivery deadline, billable kilograms and transport allowance in cents. Faster service generally carries a larger allowance.

Times are minutes after midnight. A feeder must finish unloading by the outbound cutoff. The outbound run must deliver by the parcel deadline and use its assigned tariff. Both time limits include equality. Quarter-hour schedules can give several trips identical times.

The count for each tier covers all feasible parcel and trip combinations. The total sums the remaining allowance in thousandths of a cent. Each leg charges a fixed fee plus cents per kilogram. The calculation also includes a feeder credit, express supplement and storage per kilogram per minute of waiting. Negative margins identify overruns.

These are alternative quotes. The model ignores capacity competition and unexpected delays.
