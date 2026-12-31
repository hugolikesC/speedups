# Schedule drift on water meter rounds

A crew budgets one minute per meter. Each step covers the current reading and the walk to the next stop. Its cost is the number of seconds above or below that allowance. A forecast returns the next unread meter and cumulative drift for the requested visits. Positive drift means the crew is behind schedule.

Each district has a recurring circuit. Nearby meter banks have shorter walks than individual houses, and crossing between blocks adds time. Some crews first verify newly installed meters on a short street before joining the regular circuit. Those checks happen once per itinerary.

Forecasts start at a scheduled departure or a handover along the route. Changing the horizon changes only visit counts. Durations are synthetic and repeat on every circuit. The model excludes breaks, failed readings and route changes. Very long forecasts illustrate repeated rounds without representing a single shift.
