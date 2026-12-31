# When only some rows of a label match

Two root rows share label 4 and have weights −5 and 5. Only the second row joins a child of weight 3. The group has one match worth 15. Adding the weights too early loses that result.

Every case mixes successful and unsuccessful rows under at least one label. A row must satisfy all branches itself. Different rows can each satisfy one branch while their group has no complete match. One chain hides a missing key until the final link. Other cases preserve counts through zero weights, cancellations and duplicate rows. The checks verify surviving root positions and ordered totals.
