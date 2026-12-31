# Glaze allowances for patterned ceramic tiles

A glazing line prints one band a millimetre wide per command. Each state identifies the next command. Its cost is the estimated milligrams sprayed on that band minus the design’s allowance per band. A forecast returns the next command and the cumulative difference. Positive totals mean extra glaze is needed.

Each design repeats on successive tiles. Borders and stripes receive heavier coverage than the background. A test strip with increasing coverage leads into the first band. After a nozzle interruption, a short purge sequence rejoins the pattern halfway down a tile. Small sample designs can omit these setup paths.

Operators often request several forecasts for one design. Some plans stop at tile boundaries, while others end during printing. The model fixes spray variation when compiling each design. It assumes perfect registration and ignores changes in glaze viscosity during a run.
