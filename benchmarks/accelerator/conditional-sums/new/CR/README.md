# Theatre ticket window receipts

A theatre compares pricing calendars by assuming one two-seat order in each of n ticket window sessions. The result is the combined amount collected in cents. Session x counts from zero. Advance sales use an early price, ordinary sessions use the regular price and the last sessions offer rush tickets. The seed changes the dates and prices.

A companion promotion may cross a price change. Its first and last qualifying sessions are the roots of a downward-opening quadratic. Both endpoints count. Prices are stored as half fares in whole cents, so a pair costs four half fares normally and three during the promotion.

The order fee is waived in the opening and closing sessions. With a single session the waiver applies once. This comparison holds demand fixed and ignores availability and returns. Large calendars test arithmetic bounds. The independent check counts overlapping intervals without visiting every session.
