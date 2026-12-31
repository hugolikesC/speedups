# Counting camera images by conveyor position

Five loaded trays advance one position after each inspection. The top camera sees the first tray, then the fifth, fourth, third and second. The side camera sees that same sequence three ticks ahead.

Successive uses of one setting are a program length apart. With three, four or six settings, that stride visits all five trays exactly once in five repeats. Each complete group therefore contributes the sum of the five loads to every setting. At most four leftover rotations need individual additions. With five settings each camera always sees the same tray at a given setting. A partial program adds one visit to each setting it reaches.

The calculation reads each used setting once and uses fixed storage. At most 21 parts, five exposures per part and one calibration frame give 106 images per camera per tick. Totals through 10¹⁵ ticks fit signed 64 bits. Each returned integer owns separate words. Changing loads or camera positions would require a different calculation.
