# Repair kit sourcing after a bin audit

The workshop groups spare parts into kits. Each kit starts with a common fitting and normally contains three to nine distinct parts. Each line requires one or two pieces. The part material and the kit’s service environment determine which finishes are acceptable. Several kits can share a part, and several finish rules can accept the same treatment.

Each result groups by kit. The count includes every combination of a kit line, stock bin, compatible finish and supplier bid. Each bid belongs to one supplier. The weighted total tracks the change in sourcing options for individual pieces. Newly usable bins add options, withdrawn bins subtract them and unchanged bins contribute zero. Only approved suppliers contribute to this change.

A line has up to three bins, four finishes and four bids per finish. The model ignores competition for stock and cannot establish how many complete kits can ship.
