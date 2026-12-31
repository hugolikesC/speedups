# Wire for flared sign prototypes

A sign maker builds one test harness for every permitted version of each lamp row. Row r extends independently by up to L = 2r sockets left of center and R = 3r sockets right. The connector stays at the leftmost permitted position. Each socket needs a separate lead covering its horizontal distance plus fixed slack. Slack and socket spacing are in millimetres.

Extensions a and b give a+b+1 sockets. Summing over all pairs gives C = (L+1)(R+1)(L+R+2)/2 leads. Relative to center, their signed positions in one version sum to (b(b+1)−a(a+1))/2. Summing these differences and adding L per lead gives C(L+(R−L)/3) or 7rC/3 spacing intervals.

The two prefix polynomials start at zero and their successive differences give those row counts. This requires a fixed number of integer operations. The estimate excludes wire sharing, bends and cutting waste.
