# Office mail dispatch and page counts

One tick is a business day. A clerk empties the internal mail tray each morning. A courier also collects registered packets on Tuesdays and Fridays. Both pickups precede sorting that day's arrivals. The seeded plan repeats Monday through Friday with the same daily volumes each week.

The six state fields, in order, count internal envelopes, their pages, waiting registered packets, their contents in pages, cumulative pieces dispatched and cumulative pages dispatched. Each packet needs one routing sheet at collection. Three packets containing eleven pages therefore add fourteen pages to the dispatch ledger. Waiting packets carry over between pickups.

Friday's collection leaves only Friday's arrivals in both trays at closing. After the first week, each complete week adds the same totals to the ledger. Tray sizes stay bounded and cumulative counts grow linearly. The model assumes unlimited processing capacity, reliable pickups and no holidays.

Run `python3 -IBS -bb check.py` to verify the daily loop.
