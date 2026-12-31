# Combining platform delays in one sweep

This control assumes the four names and field positions in the platform changeover comprehension. Sum seated and standing passengers in carriages by manifest reference. Each matching manifest multiplies that sum by its observation weight. Add those products by service family. Duplicate references and repeated family keys contribute separately.

For a changeover, let L be the family total times the run count, t the buffer and r the boarding reset. A release delay d with frequency f contributes f × (L × d + L × (r − t)) only when d exceeds t.

Store slope and intercept increments at each buffer and release weights at each delay. Visit distinct times in ascending order. Charge releases before applying increments at the same time to exclude ties. A zero slope can coexist with a nonzero intercept. One buffer needs only a direct scan of releases.

For N rows and U distinct event times, expected work is O(N + U log U) under ordinary hashing and unit-cost arithmetic. Auxiliary space is O(N). Distinct times increase sorting work.
