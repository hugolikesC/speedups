# Checking conveyor pace with a test tote

A technician releases a test tote at a loading point, restarts a check at a reader or selects a zone for inspection. Each step moves the tote through one zone. A request returns the arrival zone and the accumulated difference from a schedule of 800 milliseconds per zone. A negative result means the tote arrived early.

Each sorting line has a closed return belt. Loading spurs join a shared feed at separate junctions. Controller addresses can increase or decrease along each belt. Zones share their belt’s nominal transit time with small local variations. Transfers and barcode reads add delays.

The model follows a single tote through fixed settings. Return belts keep circulating because test totes bypass dispatch. It ignores queues, changing speeds and interference between totes. Separate integer sequences choose equipment, starting points and requested distances.
