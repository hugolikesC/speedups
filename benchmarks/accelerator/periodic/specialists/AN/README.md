# Jump directly to the last service invoices

The state holds the van odometer, two previous billing readings, total payments and reserve. Distances are kilometres and prices are cents. The eight-week route repeats. Tyres are billed in weeks three and seven, the workshop in week five. Each provider charges a fixed fee and a constant rate per kilometre since its last invoice.

For t weeks the invoice counts are floor((t + 1) / 4) for tyres and floor((t + 3) / 8) for the workshop. Eight distance prefixes locate the final odometer and the last invoice for each provider. A provider with no invoice retains its starting reading.

Successive mileage differences telescope. Multiply the last billed reading minus the initial reading by the rate, then add the fees. This identity also holds for negative differences. Subtract those payments from the reserve after crediting every kilometre at the two rates plus two cents.

The calculation uses a fixed number of integer operations and storage slots at every horizon. A changed billing calendar or variable rates would require a new derivation.
