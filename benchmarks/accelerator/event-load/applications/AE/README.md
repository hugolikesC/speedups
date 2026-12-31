# How many library books are out at once?

A school library network counts the reporting ticks spent at each number of borrowed books. Each record covers copies checked out together until their return scan. Its start is inclusive and its end exclusive.

Three twelve-week terms and two breaks span forty weeks. Individual visits peak after school and borrow one to three books. Staff empty return bins three times a day. About one loan in eight is a classroom set of 12 to 28 copies. Classes follow recurring weekday schedules. The last Friday closes each term with a bulk return.

The seed determines the schedule and loans. The horizon divides this calendar into equal ticks. Minute timestamps round to the nearest tick boundary, with ties rounded up. Short loans can disappear on coarse grids. The model omits inventory limits and overdue returns.

The direct control accumulates checkout and return differences in a dense array. Use it only on short grids.
