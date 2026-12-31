# Pairing parcel loads at a transfer hopper

Two lanes each deliver a fixed batch every six seconds. At each transfer the belt empties its pocket and sent counts those departures. The bypass batch joins the waiting parcels from its own lane in the empty pocket. The refill batch enters the hopper. The lanes then exchange roles. Parcel_seconds measures occupancy by charging six seconds for each parcel held after loading.

A reporting window starts with zero counters and possibly partial loads. Each lane supplies one to eight parcels per interval. From the second transfer onward the pocket holds two batches from one lane and the hopper holds one from the other. Occupancy repeats every two ticks. This assumes reliable arrivals and enough room for each load.

Each lane contributes at most twice per interval to occupancy. After n ticks every composed coefficient has magnitude at most 12n + 6. Through 10¹⁵ ticks the coefficients and generated results fit within 58 bits.
