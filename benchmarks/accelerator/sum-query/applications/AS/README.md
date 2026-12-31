# Stock cost of wholesale stationery orders

A wholesaler ships stationery kits to retailers and takes sealed kits back into stock. The query reports the net cost of goods leaving the warehouse in cents. A negative total means returns restored more stock value than shipments removed.

Each order line records the customer, kit code, quantity shipped and quantity returned. Returns can relate to earlier shipments. Several lines can name the same kit. Its contents list supplies by stock code, with whole packets and loose pieces recorded separately. For example, one packet of twelve pencils plus three loose pencils consumes fifteen units per kit.

The catalogue gives packet size, purchase cost per unit and supplier rebate per unit. The calculation applies current net unit costs to shipments and returns alike. It excludes damaged returns, changes in historical costs, packing labour and freight.
