# Where will the book trolley be?

Each query starts a library trolley at a numbered stop and asks where it arrives after a given number of moves. The second result is elapsed time in whole seconds. Each move includes handling at the departure stop and travel to the next one. Arrival alone incurs no handling time.

Each shelving section has a loading desk and a repeating round through successive bays. Shelving time varies with the number of books. Aisle turns and the return to the desk take extra time. Short paths from book returns can merge at a service lift before joining the round. Dispatches start at intake points, desks or other stops.

This synthetic timetable keeps each stop's workload fixed between visits. It excludes queues, trolley capacity and staff breaks. Very long horizons exercise integer accounting. Run `python3 -IBS -bb check.py` to check the model.
