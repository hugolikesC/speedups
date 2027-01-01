# How the additional programs were chosen

The [original 24 varied problems](../field/RESULTS.md) suggested the six families in [the plan](PLAN.md). The [24 targeted examples](applications) exercise them directly. For a third collection, the project assigned the questions below after preparing the prototype. Each author could choose how to implement the solution. The assignments specified a plain integer result, reproducible small inputs with a second calculation, no input mutation and support for the larger size.

Several questions deliberately resemble the six families. The writers had also contributed to earlier work. They were asked to use just the question and the common input contract, without reading other implementations. Prior familiarity and the choice of questions both favour some patterns. Treat the results as a test of different ways to solve particular problems. The proportion matched here does not estimate coverage of software in general.

| Code | Question |
| --- | --- |
| [D](fresh/D/workload.py) | Count nonempty fields in hand-entered lines separated by commas, treating spaces around fields as unimportant. |
| [G](fresh/G/workload.py) | Total cable required for n successive rooms in a building where the width and length grow by fixed steps and wiring runs around each room. |
| [R](fresh/R/workload.py) | Count how many order lines in an unsorted delivery list contain duplicate item identifiers. |
| [V](fresh/V/workload.py) | Count time spent in matching states by two rotating display boards that advance through the same set of labels at different fixed rates for n seconds. |
| [AA](fresh/AA/workload.py) | Calculate the number of nights when total campsite occupancy exceeds a fixed threshold using lists of arrivals and departures. |
| [AE](fresh/AE/workload.py) | Sum daily parking charges over n days for a fleet growing by a fixed number, paying in started blocks of spaces. |
| [AM](fresh/AM/workload.py) | Compute total output from n runs of a machine whose speed, number of active stations and minutes in use each grow by a fixed amount per run. |
| [AN](fresh/AN/workload.py) | Find the number of distinct one-letter words in a simple ASCII report ignoring case. |
| [AS](fresh/AS/workload.py) | Total billing over a fixed calendar of n days with a recurring cycle of demand and a capacity change during the calendar. |
| [AY](fresh/AY/workload.py) | Sum the daily maximum number of packages in any open loading lane given the events of the day. |
| [BD](fresh/BD/workload.py) | Compute how many values in two ordered sequences are exactly one apart by position. |
| [BH](fresh/BH/workload.py) | Total per-digit printing cost of n consecutive nonnegative invoice numbers given ten possibly different charges. |
| [BJ](fresh/BJ/workload.py) | Determine the maximum time between consecutive calls from the same client in a sequence of time-stamped calls. |
| [BO](fresh/BO/workload.py) | Compute the number of vehicles to book over n successive journeys when passenger numbers grow predictably and each vehicle has fixed capacity. |
| [BP](fresh/BP/workload.py) | Find how many changes of power system occur on an automated route through stations specified by next-station and power-type tables, with n moves. |
| [BQ](fresh/BQ/workload.py) | Count how many sample values are higher than their two immediate neighbours. |
| [BT](fresh/BT/workload.py) | Sum the area cost of n rectangular panels where length and width grow at fixed rates, a small cut-out has changing side and the price per area changes linearly. |
| [BU](fresh/BU/workload.py) | Determine the number of frames at which two independent repeating signals are on the same numbered phase, where each phase lasts a constant number of frames per signal. |
| [BW](fresh/BW/workload.py) | Compute total cold-storage electricity charges on n days assuming input temperatures follow a short fixed repeating pattern and the rate changes once. |
| [BY](fresh/BY/workload.py) | Count overlapping occurrences of a two-letter string in an ASCII line where letter case is ignored. |
| [CI](fresh/CI/workload.py) | Return total fuel charges along n steps in a route through a table of destinations with a fixed fee for a change of region. |
| [CJ](fresh/CJ/workload.py) | Count orders where the first and last item in each short space-separated list are the same. |
| [CO](fresh/CO/workload.py) | Compute the total ink required to print page numbers on n consecutive pages, with a given ink usage per digit. |
| [CR](fresh/CR/workload.py) | Return how much of a finite daily water supply is used over n days when demand repeats with fixed period and available supply changes once. |

The three collections are reported separately. For these new programs, use the two seeds 61,297,877 and 97,220,013 at sizes 64 and 100,000 in a running interpreter. Include all 24 and use the same block order, checks and rule for a gain as for the earlier varied programs. These samples do not time launching an interpreter.

For the [first set of compatibility checks](cases) and [the second review](review), assignments instead asked for functions that might be rejected or might raise exceptions. They cover changed arguments, order of assignments, equal or unequal labels, wraparound, nested scopes, missing entries, non-integer data and changes to the meaning of a charge. Cases deliberately test the boundary of a recogniser. They are excluded from the timing comparisons.
