# Forecasting orchard irrigation volumes

An orchard manager wants the litres delivered over a sequence of fifteen-minute slots and the controller state at the end. Each station serves several irrigation zones in rotation. A state records the next valve and the volume stored in a small balancing tank.

The pump supplies a fixed maximum volume per slot. The controller combines this supply with stored water. If the current zone can receive its full pulse, the controller delivers it and advances. Otherwise the valve waits while the tank refills. The pump cuts off when unused water reaches tank capacity. Different starting levels can then lead to the same state.

Forecasts compare a gauge reading with lower and upper estimates over the same window. Empty and full readings can produce duplicate requests. The final station may be smaller. The model assumes fixed pulse sizes and ignores changing weather, evaporation and equipment failures.
