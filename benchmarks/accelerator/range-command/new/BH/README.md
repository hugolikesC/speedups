# Staggering two reporting jobs

A scheduler launches a local summary and a snapshot export on separate workers. The export needs fresh data. Each candidate plan chooses a data release slot and the maximum delay allowed after release, both from zero through n−1. The export starts within that window. The local summary starts anywhere from slot zero through the export start, including simultaneous launches.

Slots last one minute. The score in points is a weight times the squared deviation from the desired launch gap. Summing across plans gives the numerator of a mean penalty. Different release windows count separately even when the launches coincide.

An export delayed by d fits n−d delay limits. If it starts at slot s, every gap from zero to s occurs once per fitting window. Summing their counts, gaps and squared gaps gives the specialist’s fixed polynomial. The model estimates launch spacing only. It ignores runtime and worker contention.
