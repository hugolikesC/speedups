"""Whole-number credits with spaces and tabs at array boundaries."""


def cases():
    # The five indices sum to ten, each scaled by minus one million.
    rebate = b' \t[  5\t,\t [\t"*" ,\t-1000000 \t, "x"\t ] \t]  \t'

    # (x-2)(x-4) selects indices 2 through 4. Their credits total
    # -5-6-7, with four further charges of -1.
    window = (b'\t [ 7 ,\t[ "if" , "<=" , 1,\t-6, 8 , \t'
              b'[\t"-", -3 \t, "x" ]\t,\t-1 \t]  ]\t')

    # The only roots are zero and one. Their products give 14+7.
    # The other four products give -2 times the sum of 0,1,2,3.
    cap = 10**30
    roots = (b'  [\t6,\t[ "*", \t["if", "==",\t%d , %d,\t0, -7,\t-2 ] \t,'
             b'\t [ "+" , "x" , -2\t]\t ]\t ] ' % (-cap, cap))

    # Every position gets -999999 except the last, which gets one less.
    closing = (b'\t[ 1000000000000000  , [\t"if", ">=", 0, 1,'
               b' \t-999999999999999 , -1000000\t, -999999  ]\t]\t ')

    # Keep the whitespace unchanged around the two single defects.
    excess = rebate.replace(b'-1000000', b'-1000001')
    missing = window.replace(b',\t-1', b'')
    return (
        ("rebate", rebate, -10_000_000),
        ("window", window, -22),
        ("roots", roots, 9),
        ("closing", closing, -999_999 * 10**15 - 1),
        ("excess", excess, None),
        ("missing", missing, None),
    )
