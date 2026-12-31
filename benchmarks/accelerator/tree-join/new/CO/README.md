# Rehearsal room equipment demand

A music school schedules n half-hour periods, with one room per 240 periods rounded up. Each room has its own daily opening hours and gaps between bookings. Rehearsals usually last one to three hours. Closing time and the remaining period budget can shorten them.

Each booking requests up to four instrument types, at most one type per half hour of duration. Every requested type applies throughout the rehearsal. The report groups by room and counts every combination of booking entry, period and instrument request. Room, time and instrument records each supply one match. With at most two entries per booking, the count lies between n and eight times n.

Weighted demand doubles for upstairs rooms, bulky instruments and evening periods. It also scales with quantity. Holds contribute zero and reversals cancel confirmations. The schedule leaves reversed slots unused and ignores instrument stock limits.
