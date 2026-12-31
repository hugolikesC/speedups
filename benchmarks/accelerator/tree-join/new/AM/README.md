# Auditing material edits in a simulation replay

A graphics team wants a change report per camera shot. The input budget counts object observations. Shots span 24 to 48 frames. Objects appear for 6 to 20 consecutive frames, occasionally passing behind an obstruction. The final track can be shorter, with fewer tags or material records to fit the budget.

Each observation joins its frame, every object tag and every material assignment for that object. Each assignment brings in the material's rendering passes. Replacements subtract the previous material and add the new one. Unchanged slots and hidden observations contribute to the count with zero weight.

Frame duration, visibility, tag priority, assignment sign and pass cost multiply into a signed score. At most three tags, six assignment records and three passes per material yield at most 54 combinations per observation. The score can count work under multiple tags and ignores batching, pixel coverage and hardware costs.
