# Listening time on a museum audio tour

Three racks of handheld players rotate through Maps, Models and a cleaning desk. Each tick is a four-minute slot. Four tour variants start in a repeating order. Maps plays the opening clip for the new group. Models plays the closing clip for the group that entered one slot earlier, including across schedule boundaries.

The state starts with player counts at the three stations, followed by accumulated use of the three racks in the same order. The last two fields track listening time in Maps and Models. Each gallery adds its clip length in seconds times its player count to both its own total and the visiting rack’s total. The racks then move with their usage records.

Counts only rotate, so totals and transformation coefficients grow at most linearly. The model assumes full racks, uninterrupted listening and cleaning within one slot.
