def records(data, marker):
    total = 0
    inside = 0
    records = 0
    for value in data:
        if value == marker:
            total += 1
            if inside == 0:
                records += 1
            inside = 1
        else:
            inside = 0
    return total, records
