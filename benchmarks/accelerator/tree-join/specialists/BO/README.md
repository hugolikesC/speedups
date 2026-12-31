# Weekly menu totals by recipe

Ingredient lines and serving sizes both join the menu on recipe. Each serving can therefore extend every sourcing choice for that recipe before any menu row is read.

First count delivery slots and sum their weights per vendor. Each offer carries the vendor count and multiplies the vendor total by its own weight. Group those contributions by ingredient, then repeat for lines by recipe, servings by recipe and menu entries by week. Missing keys contribute nothing. A zero total with a positive count still participates.

Each join pass keeps the current group in two local integers. A returning key reloads its saved pair, so shuffled rows and duplicates work. Only the final week labels need sorting. High key diversity increases dictionary storage, and alternating groups require more lookups. This reduction assumes the fixed CI join columns.
