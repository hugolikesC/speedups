# Saturday connections at a rail interchange

A weekend disruption desk compares replacement tickets to one destination. Each inbound route gets a count of party, departure and fare combinations, plus their combined cost in cents. A party can catch any Saturday departure at or after its feeder's actual arrival plus the walk between platforms. The same party can have several options.

The input size counts parties. About 32 share a feeder and the timetable offers roughly one onward departure per 80 parties. Express trains have shorter rides and a supplement. A flexible ticket costs more but waives the booking fee.

Each quote subtracts prepaid credit from ticket charges. The desk also assigns 12 cents per passenger minute at the interchange, including walking, and six cents per minute on board. The total compares options without assigning passengers. It assumes seats are available and ignores capacity conflicts and overnight departures.
