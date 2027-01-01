# Redundant parentheses in range totals

Twenty pairs of parentheses surround a single index in the opening case. The result must still be one variable leaf, even with an empty range. Other cases wrap a negative literal, a parameter and a whole product. The subtraction example keeps its right operand grouped. Neighboring groups catch readers that strip outer parentheses without finding the matching close.

The remaining examples distinguish subtraction from a negative operand, preserve left association and separate identifiers containing keywords. Repeated bound terms reach the coefficient and offset limits. The longest source uses 800 characters and 63 expression nodes. Equal subtrees must survive even when their difference is zero.

Run `python3 -IBS -bb check.py` to compare all eight expected results with a restricted Python syntax reader. No input range is traversed.
