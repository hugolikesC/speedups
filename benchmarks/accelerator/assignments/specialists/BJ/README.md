# Summing clearances after each guide movement

The guides use the old spread before adding the ramp for the next tick. With starting spread s and ramp r, the first and last outward movements over n ticks sum to 2s + (n − 1)r. Multiplying by n and dividing by two gives the total outward travel per rail. Sideways travel adds the same displacement to both positions.

Clearance is sampled after each move. The first movement affects n samples, the second affects n − 1 and the last affects one. These weights sum to T = n(n + 1)/2. Weighting the spread progression gives T(3s + (n − 1)r)/3. Division is exact because three consecutive integers include a multiple of three. Outward travel increases both clearances. Sideways travel increases the right clearance and decreases the left. Both totals also retain their previous values and include n copies of their initial clearance.

The formula uses a fixed number of integer operations. Bit lengths grow logarithmically with duration for bounded inputs. Contact limits or a changing ramp would require another model.
