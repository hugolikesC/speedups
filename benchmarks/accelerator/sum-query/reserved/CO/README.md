# Counting trim placements on reclaimed timber

A cabinet shop wants to know how many individual cuts its layout search could consider. Orders specify cabinet design, quantity, order ID and delivery zone. Modules list a design, module style, copies and position. Trims give a style, blank length in millimetres including saw allowance, copies and position. Offcuts record lot ID, clear length in millimetres, piece count and rack.

Every strip location on every ordered cabinet can use any piece long enough. On a 502 mm piece a 500 mm blank can start at 0, 1 or 2 mm. An exact fit has one position. The sum counts these choices across all physical copies, including repeated designs and shared module styles.

All pieces have a common profile and uninterrupted usable length. Choices are independent. The count says nothing about fitting several cuts together or fulfilling all orders.
