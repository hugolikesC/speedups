# Forecasting mixed-fleet depot tours

A dispatcher asks where a vehicle will be after a given number of stages and how many seconds will have elapsed. A state identifies a stop on a particular tour. Each step charges service at the current stop and travel to the next stop. The answer names the next stage awaiting service.

Cargo bikes make short urban trips, vans serve longer rounds and rigid trucks spend more time unloading. Each circuit starts with depot loading. Some vehicles start at satellite yards that funnel through a common inspection before entering the circuit. Dispatchers request small batches of forecasts for the same tour.

Travel uses distances in 100-metre blocks and fixed speeds of 15, 30 or 45 kilometres per hour. Service times and routes repeat exactly. The model ignores queues, traffic, breaks and shift changes. The final circuit can be shortened to fit the state budget.
