def cases():
    # Keep serial x as the newest audit sample. Assign six distinct older
    # units to six labelled stations. Two quarantined lots cannot participate.
    a, b, c, d = 31_025, 46_701, 139_008, 153_599
    held = b - a + 1
    older = ("if", "<", 0, 1, -a, "x",
             ("if", "<", 0, 1, -c, ("-", "x", held), ("-", "x", held + d - c + 1)))
    ways = older
    for used in range(1, 6):
        ways = ("*", ways, ("-", older, used))
    # The second strict test puts its zeros just outside the held lot.
    audit = ("if", "<=", 1, -(a + b), a * b, 0,
             ("if", ">", -1, c + d, -(c - 1) * (d + 1), 0, ways))

    # Count storage plans with a common quota x below one petabyte per site.
    # Each site can skip its inventory file or fit a positive payload plus
    # a header. At 2**32 blocks the offset field grows by four bytes.
    def choices(header, block):
        overhead = ("if", ">=", 0, 1, -(2**32 * block), header + 4, header)
        return ("if", "<=", 0, 1, -header, 1, ("-", ("+", "x", 1), overhead))

    small = ("*", choices(64, 1), choices(96, 64))
    medium = ("*", choices(128, 512), choices(160, 1024))
    large = ("*", choices(192, 4096), choices(256, 8192))
    plans = ("*", small, ("*", medium, large))
    return (("audit", 200_000, audit), ("quotas", 10**15, plans))
