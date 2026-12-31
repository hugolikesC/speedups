# Stock choices for rental bike maintenance

Each service ticket needs brake pads and chain lubricant. Group tickets by return station. A ticket specifies a brake fitting and lubricant grade local to its workshop. A common bike model makes one pairing frequent. Each catalogue maps a fitting or grade to approved products. Each product can have several stock lots.

A match picks one product and one lot on each branch for one ticket. Duplicate tickets count separately. Multiply the five weights per match and sum by station. Negative ticket weights model corrections, positive catalogue weights express preference and zero weights retain audit entries.

The standard product always has stock. Alternatives can sell out. Up to four pad products with four lots each and three lubricant products with three lots each give at most 144 choices per ticket. Smaller inventories respect the row budget. The model counts alternatives independently. It ignores competition for packs between tickets and changes in stock over time.
