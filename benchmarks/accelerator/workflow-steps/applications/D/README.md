# Freight car circulation

A dispatch code specifies the next leg for a rail car. Loaded cars travel
from a loading yard to a customer and return empty over the same distances.
Cars leaving repair shops join a return leg or pass through another siding.
A single-state yard repeats one shunt.

Each departure earns freight revenue only when loaded. Both directions
incur haulage and dispatch charges. A query returns the next dispatch code
and cumulative margin in cents. Cars travelling together can share a start
and have different planning horizons.

For example, a shop return costs 2,200 cents and the last empty leg costs
3,100. The next two loaded legs earn net margins of 5,000 and 10,400.
After four moves the car is ready to return empty with a margin of 10,100.

The synthetic schedules assume fixed rates and ignore delays, capacity and
maintenance decisions. Run `python3 -IBS -bb check.py` for the checks.
