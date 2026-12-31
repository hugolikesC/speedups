# District heating charges by hourly demand

A building buys heat at a fixed rate in cents per kilowatt-hour. Only energy above the hourly reservation attracts an additional unit charge. A separate network fee depends on the pressure drop through the building connection.

The model assumes a constant temperature difference between supply and return. Water flow then scales with delivered heat, and the model takes pressure drop proportional to flow squared. The reference load is the larger of reserved and peak demand. Crossing either of two percentages of reference pressure triggers a flat hourly fee. Only the higher applicable fee is paid. Equality stays in the lower band.

Hours are sorted by demand, increasing by one kilowatt-hour per step. This synthetic curve ignores weather fluctuations and thermal storage. The direct loop uses integer square roots to recover the two load limits. An empty bill costs zero. Very large inputs test arithmetic bounds.
