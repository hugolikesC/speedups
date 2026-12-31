# Comparing buzzer arrival times across a row of seats

A quiz theater connects neighboring seats with electronic relays. Two contestants press their buzzers simultaneously. A controller mounted at a seat between them records both signals. The generator selects a fixed device delay for each buzzer and a delay per seat gap in each direction, all in whole microseconds.

The loops choose the right contestant, the controller to its left and the left contestant beyond the controller. Each triple occurs once. Moving the left contestant one seat closer removes one relay delay. The reference loop uses that fact while visiting every placement.

The result is the sum of squared arrival differences in microseconds squared. Squaring prevents opposite advantages from cancelling. A comparison across different row lengths would also need the number of triples. The model assumes uniform relays within each direction and ignores timing jitter.
