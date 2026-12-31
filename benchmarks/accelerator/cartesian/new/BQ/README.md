# Projecting printer compatibility after queue changes

A print team replays sample jobs against groups of identical printers under proposed queue migrations. The sample contains short forms, reports and large drawings. Longer reports often require duplex printing. Drawings require a large tray. Smaller printer groups tend to have more features.

Color and duplex each require both suitable hardware and queue permission when requested. Tray support depends on hardware alone. For a binary requirement and availability, subtracting the requirement times the missing feature flag from one gives the acceptance flag.

Each change in acceptance is weighted by page impressions including copies and the number of printers. Summing gives the net gain or loss in compatible page–printer pairs across migrations. The model omits routing, throughput and fallback settings.
