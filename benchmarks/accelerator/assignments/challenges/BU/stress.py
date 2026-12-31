"""Fixed assignment blocks with deliberately similar variable names."""


def cases():
    return (
        (
            "prefixswap",
            "p,p1=p1-1,p+1\n"
            "p1+=p",
            ("p1", "p"),
            ((1, 1, 0), (1, 0, -1)),
        ),
        (
            "zeropadded",
            "tray0,tray00,tray01,tray1,tray10,tray = "
            "tray00+10,tray0-1,tray1+100,tray01-10,tray+1,tray10-100",
            ("tray01", "tray1", "tray00", "tray0", "tray10", "tray"),
            (
                (0, 1, 0, 0, 0, 0, 100),
                (1, 0, 0, 0, 0, 0, -10),
                (0, 0, 0, 1, 0, 0, -1),
                (0, 0, 1, 0, 0, 0, 10),
                (0, 0, 0, 0, 0, 1, 1),
                (0, 0, 0, 0, 1, 0, -100),
            ),
        ),
        (
            "lettercase",
            "A2,a2=a_2+A,a-A2\n"
            "a_2 *= -2\n"
            "a = a2 - (A2 - a_2)\n"
            "A-=a",
            ("A", "a", "A2", "a2", "a_2"),
            (
                (2, -1, 1, 0, 3, 0),
                (-1, 1, -1, 0, -3, 0),
                (1, 0, 0, 0, 1, 0),
                (0, 1, -1, 0, 0, 0),
                (0, 0, 0, 0, -2, 0),
            ),
        ),
        (
            "longprefix",
            "catalogue = catalogue_section_outer_sheet_lower_margin_correction_in_dots_100000010"
            " - catalogue_section_outer_sheet_lower_margin_correction_in_dots_10000001\n"
            "catalogue_section_outer_sheet_lower_margin_correction_in_dots_10000001 += catalogue * -7\n"
            "catalogue_section_outer_sheet_lower_margin_correction_in_dots_100000010"
            " -= catalogue_section_outer_sheet_lower_margin_correction_in_dots_10000001",
            (
                "catalogue",
                "catalogue_section_outer_sheet_lower_margin_correction_in_dots_10000001",
                "catalogue_section_outer_sheet_lower_margin_correction_in_dots_100000010",
            ),
            ((0, -1, 1, 0), (0, 8, -7, 0), (0, -8, 8, 0)),
        ),
        (
            "largesuffix",
            "e10=1000000*(1000000*e1-e)-1000000*1000000*e1+e10\n"
            "e1,e=e10+1000000,e1-e10-1000000",
            ("e10", "e", "e1"),
            (
                (1, -1000000, 0, 0),
                (-1, 1000000, 1, -1000000),
                (1, -1000000, 0, 1000000),
            ),
        ),
        (
            "resets",
            "n0_1 += n0x\n"
            "n0x *= (4 - 4)\n"
            "n0_, n0 = n0 + n0_1, n0_ - n0_1\n"
            "n0x += n0_ + n0\n"
            "n0_1 -= n0_1\n"
            "n0_ += -5\n"
            "n0 -= -5\n"
            "n0_,n0=n0,n0_\n"
            "n0x *= -1\n"
            "n0_1 += n0x + n0 + n0_\n"
            "n0x += n0_1\n"
            "n0_1 -= -1",
            ("n0x", "n0", "n0_", "n0_1"),
            (
                (0, -1, -1, 0, 0),
                (1, 1, 0, 1, -5),
                (-1, 0, 1, -1, 5),
                (0, 0, 0, 0, 1),
            ),
        ),
        (
            "tenway",
            "r,r0,r1,r01,r2,r10,r11,r12,r20,r100 = r0,r1,r01,r2,r10,r11,r12,r20,r100,r\n"
            "r100 += r - r0 + r1 - r01 + r2 - r10 + r11 - r12 + r20 - 100",
            ("r10", "r1", "r2", "r20", "r11", "r01", "r", "r0", "r100", "r12"),
            (
                (0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
                (0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0),
                (1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
                (0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0),
                (0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0),
                (0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0),
                (0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0),
                (0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0),
                (1, -1, -1, -1, -1, 1, 1, 1, 1, 1, -100),
                (0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0),
            ),
        ),
        (
            "adjacentsigns",
            "q0  *=  -2 * (5 - 7)\n"
            "q01-=q0*-3--4\n"
            "q0+=q01 - -1",
            ("q0", "q01"),
            ((16, 1, -3), (12, 1, -4)),
        ),
    )
