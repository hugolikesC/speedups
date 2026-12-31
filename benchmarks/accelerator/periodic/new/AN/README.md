# Forecasting light rail mileage through duty exchanges

Each tick covers one day of a weekly light rail timetable. Two coupled cars work the trunk line and a third serves a branch. The first three state entries give odometers by duty for the next morning, in front, rear and branch order. The last two accumulate planned train distance and planned car distance. All quantities use units of 100 metres.

Each odometer gains its service mileage and a depot movement. The trunk contributes once to train distance and twice to car distance. The branch contributes once to both. Neither plan total includes depot movements.

After Tuesday service the branch car exchanges duties with the front car. On Saturday it exchanges with the rear car. Each reading follows its vehicle. Every update permutes existing readings and adds bounded distances, so growth is linear. The model assumes all scheduled trips run and omits disruptions and replacements.
