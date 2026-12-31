# Toll bills for a recurring freight schedule

The answer is the total toll in cents across all service days. Each load lists a route, the truck’s gross weight in kilograms and the number of trucks per daytime or overnight convoy. Several loads share a route. Each toll leg records the route, a section number, billed kilometres and the number of times a truck crosses it.

Each day lists its rate card, date number and counts of daytime and overnight convoys. A card applies for consecutive days. Its bands add separate daytime and overnight rates in cents per kilometre. The zero threshold supplies the base charge. A truck pays every increment whose minimum weight it reaches, including exact ties.

The model assumes fixed loads and routes, immediate rate changes and whole billed kilometres. It omits exemptions, volume discounts and changes in cargo during a trip.
