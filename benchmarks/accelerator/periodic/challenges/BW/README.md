# When a repeated state becomes permanent

Each schedule starts with different steps and ends with at least eight copies of one step. The full state eventually stays constant for over 100 ticks. A solver that stops at the first unchanged state can miss the next period's transfer. Another case returns to its initial state at a different phase. Two schedules reverse the same opening steps and retain different answers.

The longest delay shifts one deviation per period and settles on tick 143. A separate case retains a value wider than 64 bits. Testing zero and the unit vectors proves that every phase preserves the settled values for any initial state.
