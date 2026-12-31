# Three rotating bins for sample kits

A warehouse stages each kit for three nights. At opening, the three bins hold kits that have spent one, two and three nights in storage. Each morning staff dispatch the oldest lot and roll its empty bin to receiving. Two packing lines alternate deliveries. Today and tomorrow give carton counts, with twelve kits per carton. Opening stock can include partial cartons from earlier deliveries.

The ledger records kits shipped and kit-nights billed. Each evening every kit still on site earns one kit-night. The checker reconstructs the three remaining lots from their arrival dates and obtains shipments by conservation of stock.

Each bin holds at most 216 kits. The ledger grows by at most 216 kits and 648 kit-nights daily. Increasing one line’s delivery by one carton adds at most twelve kits per bin and 36 kit-nights per day. Fields and coefficients fit in 60 bits through 10^15 days. The model excludes missed deliveries and early releases.
