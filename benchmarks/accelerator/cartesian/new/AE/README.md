# Forecasting daily milk use for a café

A café estimates how much milk to stock for small and large lattes. Each morning and afternoon record pairs forecast cup counts with sales. A pour test records recipe and measured millilitres for both sizes. One fill bias affects both readings.

Combine each morning with each afternoon and each pour test. Subtract the planned milk volume from the observed volume for the whole day, then square the difference. Opposite shift errors can cancel. Divide the sum by the number of combinations to obtain mean squared error in squared millilitres.

This model treats the shifts as independent and applies one calibration throughout the day. It omits cleaning losses and shared events that affect both shifts.
