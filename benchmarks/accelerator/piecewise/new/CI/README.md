# Warehouse penalties after a forecast revision

A warehouse plans for n days. One third of the way through, rounded down, a customer cuts the outbound forecast. If m days remain including that day, inbound deliveries initially exceed collections by m minus one pallets. The daily imbalance falls by two pallets as collections recover. After t days the backlog is t times (m minus t). It clears on the final day.

The warehouse waives penalties for the first few days after revision. Thereafter the first 24 outstanding pallets fit the reserve. A higher count incurs a flat daily overflow charge. Above 72 pallets an emergency rate replaces it. An inspection fee applies once if the reserve is exceeded on the first unwaived day.

The seed sets the waiver duration and rates in cents. The forecast assumes a steady recovery without further revisions. Long schedules test integer arithmetic beyond realistic warehouse capacity.
