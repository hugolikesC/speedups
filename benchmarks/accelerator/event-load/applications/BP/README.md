# Disk space while archival scans await transfer

An archive wants the number of minutes its staging disk spends at each occupancy level. Each finished folder reserves its estimated output size in MiB plus one MiB for a manifest. The reservation ends at transfer confirmation. Folders arriving at that minute can use the released space immediately.

A seeded generator samples morning and afternoon sessions on different scanners. Each session processes one collection of paper records, colour pages, prints or maps. Item counts and capture times determine completion times. Most files leave together at noon or 5 pm. Priority folders use earlier pickups, while review can delay release until the following day.

Short observations compress the daily schedule with outward rounding. A trailing partial day permits releases. The model assumes enough scanners and transfer capacity. Extreme horizons exercise sparse timestamps. Use the dense reference only for short schedules.

Run `python3 -IBS -bb check.py` to verify the examples.
