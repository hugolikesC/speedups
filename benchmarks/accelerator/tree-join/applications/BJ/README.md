# Aquarium census and weekly observation plans

An aquarium network uses a stock ledger to plan next week’s animal observations. Each habitat holds up to four tanks. A visit records a change of up to two animals for a species suited to the habitat’s water type. Zero records an unchanged count. Removals cannot exceed the stock on hand.

The join groups results by habitat. It pairs each ledger entry in the habitat’s tanks with every scheduled habitat day and every daily observation round for that species. A round requires one or two observers. The count includes every matching combination, even for corrections. The weighted total multiplies the closing animal counts by the scheduled observer visits.

Each entry belongs to one tank and habitat. Seven possible days and three possible rounds limit it to 21 combinations. The model assumes constant stock during the planned week and ignores staff scheduling conflicts.
