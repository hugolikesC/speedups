# Courier shuttle operating costs

A dispatcher forecasts the net cost of a fixed number of departures. Each state represents the next scheduled leg. Local depots feed shared approaches to several stops on a repeating service circuit. Most approaches are short, with longer connections from outlying depots. Urban stops generally handle more parcels over shorter distances. A return leg carries no deliveries.

Each departure charges labor by minute and mileage per 100 metres, then credits the contracted fee for parcels served there. A negative total means fees exceeded operating costs. All amounts are in tenths of a cent.

Forecasts start at depots, service stops or vehicles already in transit. Dispatchers sometimes compare different durations from one location. Integer draws preserve those locations across horizons. The final route may be shortened to fit the state budget. The model assumes repeatable demand and ignores congestion, shift changes and rerouting.
