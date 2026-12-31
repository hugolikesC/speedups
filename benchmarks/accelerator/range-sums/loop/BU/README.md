# Family ticket quotes for a basketball corner section

A corner section has n rows, starting with two seats and adding one per row. Each quote reserves consecutive seats in a single row. Adults sit together on the left and juniors on the right. Both groups must attend. A discounted pair covers the first adult and junior. Additional tickets cost their respective rates in cents.

Every seat is available. The total includes overlapping alternatives. For a nonempty section, dividing by the number of quotes gives the mean price.

A row of width w has w + 1 boundaries. Choose three to mark the start, group division and end. Each extra adult corresponds to an internal boundary in the adult block. Marking one such boundary means choosing four boundaries. The same argument holds for juniors. Summing over rows gives C(n+3,4) bookings and C(n+3,5) extras per category. The specialist combines these counts using one exact integer division.
