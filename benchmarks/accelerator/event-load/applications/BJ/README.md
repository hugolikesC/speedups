# Battery draw across a film equipment pool

The report counts how many ticks a fleet spends at each net battery power. Positive watts mean discharge and negative watts mean charging. A twelve-hour shift spans the requested number of ticks. Each pack supplies a camera, field monitor, LED panel or wireless link, chosen uniformly.

Crews collect equipment over half an hour at four calls spaced three hours apart. Run times vary by device. One pack in eight on average returns depleted from overnight use. Other packs wait up to eighteen minutes after use before docking. A charger restores about four fifths of the energy at full power and finishes at half power. Rounding down can leave a small deficit.

Shift end and the event budget can cut a cycle short. Coarse ticks can hide an entire charging phase. The model assumes independent chargers and ignores losses. The direct control scans a difference array and requires memory proportional to the horizon.
