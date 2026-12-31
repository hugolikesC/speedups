# Inertia of centered model ship tiers

Tier t carries 2t+1 ships. Their lateral indices run from −t to t, so the sum of squared indices is t(t+1)(2t+1)/3. Multiply by pitch squared and add the ship count times the squared distance of the tier from the spindle along the centerline. This gives a cubic in t. Summing its four powers gives the quartic in the specialist. The factor of six clears the power sum denominators.

For the specified dimensions and masses, the cubic after factoring out n fits signed 64 bits through 32,768 tiers. Through 1,024 tiers even the final result fits if division precedes mass scaling. Larger products use arbitrary precision.

The tests enumerate individual ships and independently reconstruct the quartic from five small totals. The model assumes identical point masses and excludes the turntable itself.
