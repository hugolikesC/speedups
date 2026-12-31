# How often is the pizza oven fully booked?

A pizzeria wants to know how long each number of oven positions is reserved. Each pizza occupies one position from loading up to, but excluding, removal. The output counts ticks at each net load, including idle time. Summing durations at or above the oven’s capacity gives time with no free positions.

The booking log spans consecutive eleven-hour trading days with at most 80 entries each. Most orders fall around dinner. Lunch brings a smaller peak. Advance orders tend to start on five-minute marks. Bakes last seven to fourteen minutes. Party orders use two consecutive batches. Negative entries release previously booked positions.

The requested horizon sets the clock resolution across all trading days. Bookings round outwards, with one shared handover between batches. Coarse ticks can inflate apparent demand. The model allows overbooking and omits overnight closures. The direct calculation stores a change per tick for short calendars.
