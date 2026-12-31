# Grain harvest projections

The generator pairs every plot with every planting plan and weather draw. It supplies n plots, n seasons and one plan per sixteen plots, rounded up. Deeper water reserves coincide with higher baseline yields and smaller heat penalties. Later varieties typically need more water. Wetter seasons tend to bring fewer hot days and less sunlight.

Each scenario starts with kilograms per hectare. Variety and sunlight adjust the baseline. Heat costs scale with exposed days. Excess water and shortfalls incur the same quadratic penalty. Multiplying by square metres and retained percentage points gives milligrams exactly.

Each scenario receives equal weight. Dividing the sum by the plan count times the season count gives the mean harvest for the whole farm. The model omits irrigation and crop failures.
