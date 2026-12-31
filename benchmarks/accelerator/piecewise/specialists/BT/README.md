# Ticket window staffing through the evening

Each staffing threshold selects a central interval. Write s = n − 1 and let c be the constant in its quadratic. Completing the square gives (2x − s)² ≤ s² + 4c. For integer slots, let r be the integer square root of the right side. The first qualifying slot is (n − r) // 2. Reflection gives the same number of excluded slots at the other end. Equality qualifies.

Start with rush staffing throughout. Subtract the busy and rush increments separately in their excluded margins. This also handles coincident thresholds. Charge the daytime rate throughout and add the price difference for staffed windows in the evening. Since the price changes after the midpoint, only the right margin reduces each increment’s evening coverage.

The method uses two integer square roots and fixed arithmetic for nonempty sessions. Independent checks locate both endpoints by binary search and charge each constant segment separately.
