# Hydraulic power error across calibration fits

A pump bench compares inferred hydraulic power with a reference for each operating point and candidate calibration. The first table records outlet and inlet pressure in kilopascals, flow in millilitres per second and reference power in milliwatts. Four delivery settings lose flow as pressure rises. The reference uses the simulated values before measurement noise.

The second table pairs pressure and flow gains in thousandths with offsets in pascals and microlitres per second. Each offset compensates for its gain near a midrange calibration point.

Corrected pressure rise times flow gives nanowatts. The sum of squared power errors across all pairs is in nW². Squaring prevents opposite errors from cancelling. The model omits temperature effects and transient behaviour.
