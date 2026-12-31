# Packing charges for orchard plot deliveries

A packing office estimates its collection bill in cents from synthetic yield records. Position x counts plot spacings along a lane from the entrance. Most plots deliver the standard carton count. A designated high-volume band delivers more, including both boundary plots. The access aisle delivers nothing even when it falls within that band.

Each carton incurs packing and transport charges. The transfer yard sits off the lane beside the access aisle. A cart qualifies only when the squared distance is strictly below the service limit. Loads exactly on the limit travel by truck. Plots beyond a gate also incur a dispatch fee and a charge per spacing from the entrance.

The model assumes fixed carton counts and excludes route sharing. Very large lanes test integer arithmetic. Run `python3 -IBS -bb check.py` to compare short bills against independently counted tariff classes.
