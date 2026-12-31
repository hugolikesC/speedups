# Bicycle rack load balance across courier shifts

A depot compares packing recipes for two panniers. Each shift records left and right rail distances from the bicycle centreline in millimetres, trips and riding minutes per trip. Longer routes leave time for fewer trips. Each recipe specifies bag and cargo masses in grams and their centres in millimetres outward from the rail. Deeper bundles move the cargo centre outward.

Choose independently from the same recipe list on each side. Subtract the two first mass moments, square the difference and multiply by riding minutes. Summing across shifts and ordered pairs gives a balance score in squared gram-millimetres times minutes. Squaring prevents opposite imbalances from cancelling. The model assumes stationary loads during each trip and ignores cornering and load shifts.
