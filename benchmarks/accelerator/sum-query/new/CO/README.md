# Comparing exterior barrel finishes

A cooperage studies variation in the exterior coating thickness of decorative barrels. It replays synthetic panel measurements against orders to assess departures from the requested thickness.

Orders record hours until dispatch, target thickness in micrometres, barrel count and area per barrel in square decimetres. Each plan specifies its ID, finish code, coat count and total hours including drying. Finishing must leave at least one whole hour for inspection.

A panel records its ID, finish code and thickness before and after one coat in micrometres. Each eligible plan uses every panel with its finish code. Multiply the measured gain by the coat count, square the deviation from target and weight by total barrel area.

The sum has units of dm² × µm². The model assumes equal gains across coats. Finishes with more observations carry more weight.
