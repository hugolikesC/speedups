# Combined flow from timed sprinkler zones

A grounds crew wants to know how many minutes a shared supply spends at each flow rate, including idle time. A valve contributes its flow in litres per minute from opening until closing. Simultaneous openings on different controllers add together.

The reporting day starts at 5 am. Controllers favour morning starts, with a second window at 6 pm. Most start settings use five-minute increments. Each controller runs two to six zones in sequence. Head count and nozzle rate determine each zone’s flow. A second pass may follow a soaking break. The same settings can recur every one to three days.

The requested size counts valve openings. The last sequence may be incomplete, and the report clips openings at its end. This synthetic model ignores pressure changes, weather and supply limits. The direct calculation stores flow changes at minute resolution and scans the entire report, so it suits short windows.
