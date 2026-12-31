# Variable packing charges for a dispatch run

A fulfillment desk estimates the invoice for n parcels in packing order. Each zero-based position x incurs a carton charge and a price per cushioning sheet, all in whole cents. Fragile items need extra sheets. A contract lowers the sheet price starting at a specified parcel index. Earlier parcels retain the original rate. Gift parcels also need a printed sleeve.

The generator chooses two overlapping blocks of orders and a volume break within the fragile block on large runs. Rounding can merge boundaries on short runs. Each quadratic multiplies two signed distances from endpoints. For fragile parcels both roots qualify. For gift parcels the roots sit one position outside the qualifying block and are excluded.

The model assumes contiguous groups, fixed package sizes and no tax or waste. The literal sum suits short runs. Checks price long runs by counting sheets in each tier.
