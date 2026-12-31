# Participant metres for shuttle drills

Every practice wave can use every fitting plan and bay. A single pass over waves totals runners per lane, short repetitions across all runners and sets, and long repetitions on the same basis. Walks count once per runner. Each repetition contributes twice its turning distance.

The catalogue uses whole metres. Bays reach 35 metres and plans require at least 10 metres including clearance. Two small arrays group lanes and lane-weighted walking distances by bay depth. Summing from deep to shallow includes every bay meeting each minimum, including exact fits. Each plan then contributes its walking total and both turning distances multiplied by available lanes. Multiplying these three totals by the corresponding wave totals preserves duplicate bookings.

For at most 25 plan and bay pairs the solver checks fit directly. Overall work is linear in the three table lengths with constant auxiliary space under these depth bounds.
