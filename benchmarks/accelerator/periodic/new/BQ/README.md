# Dispatching batches from three staging lanes

Three staging lanes sit between west and east loading docks. The state records tote counts in west, centre and east order, followed by cumulative totes shipped through each dock, internal movement in tote-metres and waiting time in tote-minutes.

One tick covers a dispatch wave lasting three to ten minutes. All totes present at the start accrue that wait. The batch nearest the chosen dock ships. Each remaining batch shifts one lane toward that dock, adding its tote count times the distance crossed to the movement total. A new batch enters the opposite end.

Four loading appointments repeat over six to ten waves. Three consecutive departures toward one dock clear all batches present before those departures. Each lane holds 4 to 35 totes. Transfers never split or duplicate a batch, so cumulative totals and their coefficients grow at most linearly. The model excludes loading delays and travel outside the lanes.
