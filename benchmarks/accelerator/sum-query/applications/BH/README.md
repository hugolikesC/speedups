# Shipping flat-pack furniture

The query estimates the total cost in cents of shipping a batch of furniture orders. Each delivery selects one tariff by zone. Each order line specifies a product, a quantity and an optional wrapping charge per carton. A product may need a large panel carton and several smaller accessory cartons. Orders can share a product, so each line must include every carton type for that product.

The carrier charges a base amount per carton, a price per billed kilogram and a fee for each flight of stairs when no lift is available. The query adds packing materials and wrapping, then multiplies by the number of cartons of that type per unit and the quantity ordered.

The model assumes every carton fits an available lift. It excludes taxes, volume discounts, shared packaging and flat fees per delivery.
