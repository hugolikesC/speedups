# Parcel distance on a weekly delivery circuit

A van visits seven hubs in sequence, travelling one leg per day. At each departure the hub loads parcels bound for the next three hubs. The same distances and manifests repeat weekly.

Before loading, the first two fields count parcels already aboard with one or two legs left. The remaining fields accumulate kilometres driven, parcel-kilometres and deliveries. Each leg adds its length once for the van and once per parcel aboard. Parcels reaching their destination leave at arrival. Those with two legs left move into the next delivery group. Opening cargo comes from the previous two days and the reporting counters start at zero.

At most 112 parcels travel up to 217 kilometres per day. After two legs the opening cargo has cleared, so the running totals and composed map entries grow at most linearly. The model assumes fixed routes, adequate capacity and no missed departures.
