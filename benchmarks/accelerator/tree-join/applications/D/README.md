# Nursery sowing options by bay

Each order records priority, variety, tray pool and bay. The variety determines a tray format. Each bay stocks its own pool for each format. Orders can share seed and tray inventory.

The seed and tray tables record weight, supplier, inventory key and lot serial. Match seeds by variety and trays by pool. A treatment or wash option records capacity, lot serial, machine and shift. Match each option to its lot. Count complete alternatives per bay. Each contributes its signed seed quality score multiplied by order priority, tray quantity and both capacities.

Each variety has at most four seed lots and each pool at most six tray lots. Each lot has up to three slots. A primary lot always has a slot, so an order has between one and 216 alternatives. The model counts possibilities independently. It does not reserve stock or resolve scheduling conflicts across orders.
