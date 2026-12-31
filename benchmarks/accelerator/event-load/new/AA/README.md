# Forklift demand around loading windows

A dispatcher counts how long planned work exceeds staffed forklift capacity. Reservations add forklifts and crew coverage subtracts them. A positive balance measures unmet demand. Negative values count spare machines. Zero includes idle time and periods when every available forklift is booked.

Each zone files up to 40 records over a ten-hour shift. Larger sheets include two crews with staggered breaks. Sheets with fewer than three records contain only tasks. Receiving work clusters after inbound arrivals, shipping work finishes near dispatch deadlines, and replenishment fills other windows. Pallet counts determine how many forklifts a task requests and how many five-minute slots it lasts.

Zones share shifts when the reporting grid is short. Both endpoints round down to grid ticks, so some brief reservations disappear. The model pools capacity and ignores travel between zones. The dense histogram is intended only for short horizons.
