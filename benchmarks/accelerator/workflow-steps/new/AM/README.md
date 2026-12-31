# Delivery tote handoffs between local zones

A dispatch desk projects how far a tote exchange will drift from its timetable. Each state is a pickup zone. Within a district a van circulates clockwise around a rectangular loop. Exterior pickup points feed toward that loop, while interior lanes reach the nearer side street. A partial final district feeds into the one above it.

Each handoff takes the zone's fixed travel time plus ten seconds of preparation and nine seconds per tote. Subtract the scheduled 180 seconds. A positive total means late arrival and a negative total means spare time. The other output identifies the receiving zone.

For example, four successive deviations of −10, 15, 30 and −20 seconds leave the exchange 15 seconds late. Reviews favor busy zones. The model holds loads and traffic fixed and assumes immediate transfer without waiting for another vehicle.
