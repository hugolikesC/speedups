# Automotive paint inspection records

A shop sprays two to five test panels per paint batch. Each panel receives two shade readings, or three for a metallic formula. The export stops at n shade readings, so the last panel or batch can be incomplete. A shared mix shift and panel variation influence both shade and gloss. A nonzero first gloss deviation increases the chance of a second spot check.

Each review combines one shade reading and one gloss spot on the same panel with one wet sample from its batch. Results group by spray booth. The two signed deviations multiply. Other rows have unit weight. More samples give a batch more influence, so the total is an unnormalized diagnostic.

Every shade reading has one or two matching spots and one to three wet samples. This bounds the count between n and 6n. The synthetic model omits missing inspections, instrument drift and rework.
