# Locker fees during a busy session

A visitor keeps a locker from opening until closing. The operator wants the total charge in cents. Each position is a fifteen-minute slot. A grace period of one or two slots waives every charge. Later slots cost a base rate plus any applicable supplements.

The synthetic demand score multiplies the number of earlier slots by the number of later slots. It peaks at the middle of the session. One supplement starts when demand reaches a specified percentage of that maximum. A second applies only above a higher percentage. Rounding the first threshold up and the second down preserves those different comparisons using integers. Sessions without interior slots incur no supplements.

The check finds each boundary by binary search and counts chargeable slots by symmetry. The model assumes one daily peak and ignores actual arrivals. Very large sessions test arithmetic beyond realistic opening hours.
