"""Two shifts, with one worker moving from packing to picking."""


def cases():
    picking = ("+", 4, "x")
    packing = ("-", 7, "x")
    return (
        # Pickers minus packers gives 4 - 7 = -3 and 5 - 6 = -1.
        ("imbalance", ("-", picking, packing), -4),
        # Possible picker and packer pairs number 4 * 7 = 28 and 5 * 6 = 30.
        ("pairings", ("*", picking, packing), 58),
        # Count pickers on the first shift and packers on the second, 4 and 6.
        ("rotation", ("if", "==", 0, 1, 0, picking, packing), 10),
    )
