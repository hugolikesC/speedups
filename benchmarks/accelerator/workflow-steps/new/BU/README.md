# Balancing ferry engine hours

Each state is one daily duty on a home port’s repeating roster. Each ferry returns home after its round trips. The daily cost is sailing time in seconds minus an eight-hour allowance. A positive balance means extra engine use. The answer gives the next duty and the accumulated balance after the requested days.

Ports use one to four weeks of assignments. Weekend demand changes trip counts. On Wednesdays, larger fleets place one ferry on standby. It swaps the next day’s assignment with the busiest ferry. Sunday handovers rotate the fleet. Every handover assigns each duty exactly once. A final relief vessel can follow a shorter roster.

Queries cover groups of vessels with different review dates. The model assumes interchangeable ferries at each port and fixed sailing times. It excludes docking time, breakdowns and weather. Very long forecasts test arithmetic beyond realistic planning periods.
