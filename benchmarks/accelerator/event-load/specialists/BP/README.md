# Staging occupancy by occupied week

Most scans leave in batches. Even a folder held for review leaves by noon the next day. The solver combines changes at matching timestamps in weekly tables and reuses the current table while scanning a session. A reservation crossing a week boundary splits there. Its two half-open pieces cover exactly the original minutes.

Each weekly sweep starts and finishes at zero load, so weeks can be processed in any order. Occupancy stays constant between sorted boundaries. The solver adds each occupied span to its MiB level and subtracts the total occupied time from the horizon to recover idle minutes, including entirely absent weeks.

Crowded short observations use a bounded difference array. Small batches and reservations crossing multiple week boundaries use one sparse table. Storage is linear in event count. Dictionary updates take expected constant time. Sorting many distinct output levels can dominate.
