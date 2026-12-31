# Paper cutter travel for a weaving card

A print shop cuts horizontal slits in an oval panel. Row x counts feed steps from zero. The panel centerline shifts right by a fixed amount per row. All horizontal distances use hundredths of a millimetre. The carriage starts at the left rail, approaches the left endpoint, cuts to the right endpoint and returns to the rail. Total travel is twice the right endpoint’s distance from the rail.

The oval has horizontal radius 5u and vertical radius 5k rows. By the ellipse equation, a slit of half-width 4u fits within 3k rows of the middle. A shorter slit of half-width 3u fits within 4k rows. Boundary contact counts. Other rows require no travel.

The estimate excludes paper feed and blade lift. Very large row counts test exact arithmetic beyond practical sheet sizes.
