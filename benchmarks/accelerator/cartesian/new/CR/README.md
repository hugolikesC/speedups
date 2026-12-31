# Comparing climate probe calibrations in a plant nursery

Each observation pairs a probe with reference instruments. Temperature uses tenths of a degree Celsius and relative humidity uses tenths of a percentage point. Warmer periods tend to be drier. Misting can bias the humidity probe.

Each bench trial estimates both biases at 15 and 35 degrees Celsius. Every observation is replayed with every trial. Both corrections interpolate using the probe temperature. The expression measures the reduction in squared error, weighting one degree like five humidity points.

Divide the total by 100,000,000 and the number of pairs for the mean improvement. Negative values indicate worse accuracy. The model weights trials equally and omits sensor ageing and time lags.
