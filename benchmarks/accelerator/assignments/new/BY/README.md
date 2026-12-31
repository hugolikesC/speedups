# Three-week GPU reservations for a rendering studio

Each tick covers one billing week. The studio keeps a core pool and books extra cloud GPUs for three weeks each. Held capacity includes the core and two older groups entering their second and final weeks. New bookings join before billing. Expiring GPUs leave afterward. The ramp gives the weekly increase in new bookings.

The ledger accumulates GPU-weeks and tracks a signed cash balance in cents. A weekly transfer adds 500,000 cents. Each active GPU costs 8,400 cents per week. Starting a reservation locks another 2,500 cents per GPU until expiry. The opening balance already accounts for earlier deposits.

Only three temporary groups overlap. Their sizes grow at most linearly, so cumulative usage and cash grow at most quadratically. Summing three arithmetic progressions bounds each affine entry after t weeks by 1,000,000 × (t + 1)². Through 10¹⁵ weeks even state values fit in 150 bits. The projection assumes fixed rates and unlimited availability.
