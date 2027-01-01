def cases():
    # Every distinct alternative splits on the same middle byte.
    text = (b"Morning retrieval estimate for the reading room. " * 6)[:255]
    forms = tuple(text + bytes([255 - i]) + text for i in range(125))
    wide = forms + (forms[1], forms[-1], bytes(bytearray(forms[0])))

    # Each new version follows the preceding version through every old test.
    # In 257 bytes the last 64 begin at 193. The prefix bisects at 96.
    ramp = bytes(range(256))
    row = bytearray(ramp + b"\x00")
    versions = [bytes(row)]
    edges = (192, 193, 0, 256, 95, 96, 208, 209, 240, 241, 255)
    changes = edges + tuple(i for i in range(1, 128) if i not in edges)
    for offset in changes[:124]:
        row[offset] ^= 255
        versions.append(bytes(row))
    deep = tuple(versions) + (versions[63], versions[-1], versions[0])

    # Collide lengths in slots zero and 127. Delay the first long repeat.
    stripe = ramp[:128]
    roots = tuple(stripe * i for i in range(2, 14))
    edits = tuple(line[:-64] + b"\xff" + line[-63:] for line in roots)
    border = (ramp[:-1], ramp[:127], ramp[:-1][::-1], ramp + ramp[:127])
    mixed = ((None, stripe, b"", stripe[::-1]) + roots + border + (stripe, None)
             + edits + (stripe[::-1], b"") + roots[::-1] + border[::-1] + edits[::-1])

    # Changing both ends tests tail precedence. A common tail then needs
    # a separate prefix comparison. Read back the columns after the rows.
    grid = tuple(bytes([a]) + ramp[1:192] + bytes([192 + b]) + ramp[193:]
                 for a in range(8) for b in range(8))
    columns = tuple(grid[8*a + b] for b in range(8) for a in range(8))
    # Insert one last new child at position 127, encoded as link 128.
    crossed = grid + columns[:-1] + (b"\xff" + grid[-1][1:],)
    return (
        ("One changing field in a long report", wide),
        ("Successive edits and old versions", deep),
        ("Colliding lengths and empty requests", mixed),
        ("Independent header and tail changes", crossed),
    )
