# Consecutive transfers of occupancy

Loads track changes from a reference occupancy. Each shift includes its start and excludes its end. In relay, four teams cover twelve ticks continuously. Vacancy introduces a one-tick gap and a one-tick overlap. Relief includes two identical releases that both count. In stagger, two opposing schedules cancel despite changing teams at different times. Instant has no elapsed time.

Each roster rotation yields five ticks at load five, three at zero and two at minus three. Longgap leaves only six active ticks across a huge horizon. Fleet transfers thousands of station adjustments one tick past halfway. Its signed integral exceeds 64-bit range.

The checks sum covering events independently between consecutive boundaries, replay short timelines tick by tick and verify total duration and signed area.
