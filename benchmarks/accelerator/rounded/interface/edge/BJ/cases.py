"""Cooling rack invoices in cents for bakeries with different oven counts."""


def cases():
    order = dict(n=6, base=2, step=3, size=8, bundle=7200, unit=935)
    loading = dict(n=7, base=4, step=4, size=8, bundle=7200, unit=930, carry=15)
    returns = dict(n=8, base=1, step=5, size=6, bundle=5400, credit=780)

    discount = 0
    for racks in (2, 5, 8, 11, 14, 17):
        boxes, loose = divmod(racks, 8)
        discount += 7200 * boxes + 935 * loose

    freight = 0
    for ovens in range(7):
        boxes, loose = divmod(4 + ovens * 4, 8)
        freight += boxes * (7200 + 15 * ovens) + loose * 930

    # This supplier ships whole cartons and refunds unused racks.
    refund = 0
    for racks in range(1, 37, 5):
        boxes = (racks + 5) // 6
        refund += boxes * 5400 - (6 * boxes - racks) * 780

    return (
        ("carton discount",
         "sum(unit*(base + step*x) - (unit*size - bundle)*((step*x + base)//size) for x in range(n))",
         order, discount),
        ("loading fee",
         "sum((bundle + carry*x)*((step*x + base)//size) + unit*(base + step*x - size*((base + x*step)//size)) for x in range(n))",
         loading, freight),
        ("unused rack credit",
         "sum(credit*(base + step*x) - (bundle - credit*size)*((-base - step*x)//size) for x in range(n))",
         returns, refund),
        ("zero carton capacity",
         "sum(unit*(base + step*x) - (unit*size - bundle)*((base + x*step)//size) for x in range(n))",
         dict(order, size=0), None),
        # Adding one changes the intercept even though every count still agrees.
        ("mismatched rack counts",
         "sum((bundle + carry*x)*((step*x + base)//size) + unit*(base + step*x - size*((base + 1 + x*step)//size)) for x in range(n))",
         loading.copy(), None),
        ("nested carton rounding",
         "sum(credit*(base + step*x) - (bundle - credit*size)*(((-base - step*x)//size)//2) for x in range(n))",
         returns.copy(), None),
    )
