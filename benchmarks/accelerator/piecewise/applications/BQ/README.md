# Lens travel and guide wear

A focus motor moves a lens carriage in equal increments of 2 to 8 micrometres. At increment x the starting position is x times the pitch. The guide load score includes a fixed preload and one extra point for every micrometre away from the spring’s neutral position.

For a sweep ending at index L, the motor controller uses x(L − x) as its speed request. Two integer thresholds select slow, medium or fast travel. Each speed multiplies the load score to give wear points per micrometre. The result sums wear above the distance allowance and adds a fixed charge at each endpoint. A single increment incurs one endpoint charge. An empty sweep costs zero.

Negative totals indicate unused allowance. The scores are synthetic and assume fixed alignment and repeatable motion. Large sweeps exercise integer arithmetic beyond physical lens travel. No wear score predicts service life.
