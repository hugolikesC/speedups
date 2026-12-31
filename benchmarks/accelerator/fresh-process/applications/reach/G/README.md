# Morning train connections

Each vertex is a station. A directed edge represents a train to its next stop. Station numbers are shuffled across roughly equal, disconnected regions. Local trains circle both ways, usually serving five to twelve stops. Some departures skip a stop or duplicate another service.

Each new loop sends a train to a randomly chosen earlier hub in its region. One third of these links get a return service on average.

Trips to the regional centre, trips from it, random regional pairs and trips to any station have respective sampling weights of 3, 1, 3 and 1. The model ignores schedules, transfer times and capacity.

Run `python3 -IBS -bb check.py` locally.
