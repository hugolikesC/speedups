# Fabric area for fitted furniture covers

An upholstery shop needs the total area of rectangular fabric pieces for
its outstanding cover orders. Each pattern row in `covers` gives a style
code, finished width and height in millimetres, and copies per cover.
Arm caps come in pairs. Each `upholstery` row gives the batch quantity,
style code and allowances for each side and each end.

The query matches every batch to all panels of the same style. It adds the
fabric allowances before multiplying the cut dimensions, then counts each
piece in every ordered cover. The result is square millimetres. Repeated
orders count separately.

The generator favours early catalogue styles and small orders. The smallest
catalogues can represent just one or two replacement panels. Area excludes
waste from arranging pieces on a roll, matching printed motifs and cutting
around fabric defects.
