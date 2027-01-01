"""Spacing around parameter names in rounded integer sums."""


def examples():
    def job(body, **values):
        return "sum(" + body + " for x in range(n))", dict(n=35, **values)

    calibration = dict(gain_2=-3, bias7=11, bin_3=8)
    return (
        # The same line with compact, spaced and asymmetric boundaries.
        job("(gain_2*x+bias7)//bin_3", **calibration),
        job("( gain_2 * x + bias7 ) // bin_3", **calibration),
        job("(gain_2  *x+  bias7)//  bin_3", **calibration),
        job("(gain_2*  x  +bias7)   //bin_3", **calibration),

        # Digits or underscores can distinguish a parameter from a loop name.
        job("(x2*x-x_2)//n_2", x2=9, x_2=4, n_2=3),
        job("(phase__9+step09*x)//span_", phase__9=1, step09=-5, span_=8),
        job("(for2*x + in_1)//range2", for2=5, in_1=2, range2=4),
        job("((2*rate1*x)//(2*d_4)) - (rate1 * x //d_4)", rate1=7, d_4=9),
        job("x//width2**2 + width2 ** ( 3 )", width2=4),
        job("-(x//step_7)**2+-step_7**2", step_7=9),
        job("((Tick9*x--k_1)//+Bin_2) * k_1", Tick9=-6, k_1=2, Bin_2=11),
        ("sum ( (x//d_2)for x in range ( n ) )", {"n": 13, "d_2": 4}),

        # A redundant group around the range argument or the generator.
        ("sum(x//d2 for x in range((n)))", {"n": 13, "d2": 4}),
        ("sum((x//d_2 for x in range(n)))", {"n": 13, "d_2": 4}),

        # Spaces cannot glue fragments of an identifier or a compound operator.
        job("x//bin 3", bin3=8),
        job("x//bin _3", bin_3=8),
        job("x//bin_ 3", bin_3=8),
        job("(rate2 x+1)//d_1", rate2=3, d_1=5),
        job("(rate2x+1)//d_1", rate2=3, d_1=5),
        job("x/ /bin_3", bin_3=8),
        job("x//bin_3 * *2", bin_3=8),
        ("sum(x//d_2for x in range(n))", {"n": 13, "d_2": 4}),

        # A numeric separator and a named exponent are outside the grammar.
        job("(2_1*x)//step2", step2=5),
        job("(x//step2)** power_2", step2=5, power_2=2),
    )
