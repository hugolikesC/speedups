# Kiln energy allowance by batch

A ceramics workshop budgets electricity for a campaign of consecutive firings. The total is in watt-hours. Batch zero heats a cold chamber. Later batches share a lower fixed allowance. Each loaded shelf adds a charge. A planned switch to lighter shelves reduces that charge starting with the first batch using them.

The workshop expects demand to peak mid-campaign. For batch x and span s equal to the larger of one and n minus one, planned demand is `4*x*(s-x)/s²`. At or above a seeded fraction of peak demand the workshop fills extra shelves. Rounding the threshold upward after multiplying by s² preserves equality exactly. A single firing uses the light load. An empty campaign costs zero.

The direct loop adds shelf charges to the known chamber total. The model estimates a budget under fixed assumptions. It ignores interrupted campaigns, kiln temperatures and feedback from actual usage.
