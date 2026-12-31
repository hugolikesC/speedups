# Pricing a meal box catalogue

A retailer wants the mean advertised price across selectable meal boxes. This query supplies the numerator in cents. Each valid selection counts once, even when two products cost the same.

Each row starts with a product number. A plan specifies a kitchen, serving count and packing fee. A main specifies its kitchen, featured staple and price per serving. A side lists its staple, required dressing style and price per serving. A dressing lists its style, grams per serving and cents per gram.

The main must come from the plan's kitchen. Sides are available across kitchens and must feature a different staple. Each side accepts only its requested dressing style. Packing is charged once per box.

The house range pairs rice with potato. Popular staples and dressing styles recur more often than others. The model ignores stock limits, discounts and customer preferences.
