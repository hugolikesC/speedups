# Lighting kit reservations for large events

Each scenario combines a reservation, depot inventory, supplier quote and carrier tariff. Larger venue counts increase kit demand and route length. The generator samples one inventory state per four reservations, one supplier quote per sixteen and one carrier tariff per eight, rounding up.

Orders start at sixteen kits. The depot owns twelve and uses ready and standby kits first, paying daily costs and a preparation fee per standby kit. A supplier delivers the balance for a flat charge plus inspection, first-day and discounted extension rates per kit. Delivery to venues and collection each incur dispatch, distance, stop and handling charges.

The result sums costs in cents across equally weighted scenarios. The model assumes unlimited supplier capacity and identical outbound and collection routes.
