# Weekly courier pickup slots

A consolidation centre reviews fallback pickups during a backlog. Each recurring courier run takes parcels to the same sorting hub. A slot records weekday from Monday through Sunday, booking cutoff, scheduled departure and run number. Clock values are minutes since Monday midnight.

Each manifest travels intact. Its row gives the final and first packing times, then parcel counts for the first and final lots respectively. Both lots must finish strictly before booking closes. Later slots in the same week remain available.

A historical observation contains run number, signed departure deviation, driving time and intake delay in minutes. Replaying these together preserves their correlation. A late departure leaves the cutoff unchanged.

Each weekday reports the number of eligible slot, manifest and observation combinations and their summed parcel-minutes from packing to hub scan. Repeated observations carry repeated weight. These alternatives assume spare capacity and cannot establish actual weekly throughput.
