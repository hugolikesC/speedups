# When sibling joins match different parent rows

One child needs a first key of 1. Its sibling needs a second key of 20. Parent rows with pairs (1, 10) and (2, 20) satisfy each child separately. Swapping the second keys creates one complete match while preserving every column’s values.

Three siblings can also match in every pair without ever matching together. Other cases hide the split below the root or reveal it only after checking descendants. Repeated rows magnify the effect of pairing popular keys. A missing group differs from a group whose matches have zero weight or cancel each other.
