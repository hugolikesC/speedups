"""Signed adjustments near the limits for rounded planning costs."""


def examples():
    def job(body, **params):
        return "sum(" + body + " for x in range(n))", dict(params, n=31)

    limit = 10**15
    fee = 10**6
    jobs = [
        job("rebate + rate*((stock + gain*x)//pack)",
            rebate=-200, rate=150, stock=36, gain=4, pack=8),
        job("(stock + change*x)//(space - reserve)",
            stock=91, change=-2, space=12, reserve=3),
    ]
    for delta in (0, 1):
        jobs.extend((
            # Both slope signs and both intercept signs after collection.
            job("(base*x + extra*x - 6)//11", base=limit-1, extra=1+delta),
            job("(base*x + loss*x + 3)//9", base=1-limit, loss=-1-delta),
            job("(4*x + left + right)//7", left=4-limit, right=-4-delta),
            job("(base + base + adjustment - x)//5",
                base=limit, adjustment=delta-limit),
            # The divisor must remain positive and within the line limit.
            job("(x+1)//(capacity+change)", capacity=limit, change=1-limit-delta),
            job("(x+5)//(width-trim)", width=limit-1, trim=-1-delta),
            # Small net coefficients made from nearly cancelling large values.
            job("(rate-discount)*(x//7)", rate=limit, discount=limit-fee-delta),
            job("(debit+credit)*x*x*(x//3)", debit=-limit, credit=limit-fee-delta),
            # A discarded polynomial still has to meet the intermediate limit.
            job("0*(v**3*scale+shift) + (x-3)//5", v=-limit, scale=limit, shift=-delta),
            # Two contributions to x combine before the full product is checked.
            job("0*((v**2*(1-x))*(v**2*(1+x)**2)) + x//3",
                v=-limit + delta*(limit//5)),
            # A unit adjustment can break proportionality at full scale.
            job("(a*x+b)//d - ((a+a)*x+b+b+adjust)//(d+d)",
                a=-limit//2, b=limit//2-1, d=limit//2, adjust=delta),
        ))
    return tuple(jobs)
