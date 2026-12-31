# Learner-minutes from class and timetable totals

This specialist assumes the exact bookings, blocks and slots schema of the community class query. A booking matches a block by class number. A slot matches that same block by timetable number. The booking ticket number plays no role.

First sum booked places minus withdrawals for each class. Separately sum closing time minus opening time minus breaks for each timetable. For one block, every matching booking pairs with every matching slot. The distributive law therefore gives its full contribution as the class total times the number of open weeks times the timetable total. Add that product once per physical block. Missing keys contribute zero. Duplicate rows contribute independently, and arbitrary signed integers remain exact even when subtotals cancel.

An empty table gives zero immediately. A single block needs just two filtered scans and constant extra space. Otherwise the three passes take expected linear time in the combined row count. Two dictionaries use space proportional to distinct class and timetable keys. The calculation retains nothing between calls and makes no assumptions about key ranges or row order.
