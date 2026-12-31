# Weighing watering routes along nursery rows

Row r has one central pot and r pots on either side. Consider every contiguous run containing the central pot. A cart starts one pot spacing before the first selected pot, carrying one water dose per stop. It drops each dose on arrival. The result sums mass times distance across all candidate runs, in gram-centimetres. It excludes repositioning and return trips.

The cart moves L spacings on a run of length L. Its doses travel one through L spacings respectively, totalling L(L + 1)/2. Set k to r + 1. Summing over both endpoint distances from zero through k − 1 gives k³ cart movements and k²(k + 1)(7k − 1)/12 dose movements.

The specialist sums these polynomials over all rows with a fixed number of exact integer operations. The model assumes uniform spacing and dose size. Very large row counts test arithmetic beyond realistic nursery sizes.
