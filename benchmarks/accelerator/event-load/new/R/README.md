# How long was the concert room at each headcount?

Each record adds people from arrival up to departure, measured in integer clock ticks. A party keeps its booking during intermission. A negative record removes the members who visit the lobby for part of that interval. The result counts ticks at every observed headcount, including time when the room is empty.

The calendar divides the reporting window into six-hour performance slots. Each slot has two sets and a break. Crew arrive before performers, ushers change shifts at the break and most ticket parties arrive shortly before the opening. Pairs are common, with some solo listeners and larger groups. Some visitors attend only one set.

Local minutes round to the nearest reporting tick. Coarse clocks can merge boundaries or erase short visits. Very small samples omit staff. The model assumes accurate booking records and imposes no capacity limit. The dense reference requires a short horizon.
