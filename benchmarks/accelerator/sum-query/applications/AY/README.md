# Staffing local parcel locker rounds

A dispatcher estimates how many seconds couriers will spend at locker banks during a planning period. A duty assigns a courier to a route for one to three runs and may require an audit at each stop. Each route serves up to eight banks. Every duty on the route visits every bank, even when two banks have identical forecasts.

Each bank records its route, controller model, expected deliveries and expected returns per visit. Busier banks can have more returns. The courier profile supplies handling times and a fixed setup time. The controller profile supplies login and door operation times. Matching the profiles and adding the separate costs gives the total on-site workload across scheduled runs.

The forecast holds parcel counts constant across visits. It excludes travel, queues, full compartments and unscheduled collections.
