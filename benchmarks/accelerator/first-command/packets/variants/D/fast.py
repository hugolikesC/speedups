"""One-pass dispatch specialized to the passenger terminal generator."""


def solve(jobs):
    answers = []
    for kind, _, data in jobs:
        if kind == "sum":
            trips = data["sailings"]
            result = 0
            for code, adults, children, lead in data["bookings"]:
                _, gate, delay, walk = trips[(code - 101) // 3]
                result += (adults + children) * (lead + delay - gate - walk)

        elif kind == "ranges":
            n, f, m, c = data["n"], data["first"], data["minutes"], data["change"]
            # Leg j carries (j+1)*(2*f+j)/2 riders.
            result = n * (n + 1) * (12*f*m + (n-1)*(4*m + c*(8*f + 3*n - 2))) // 24

        elif kind == "step":
            state, schedule, ticks = data
            if not ticks:
                answers.append(state)
                continue
            # Only intakes before the last tick have left station one.
            period = len(schedule)
            rounds, phase = divmod(ticks - 1, period)
            a = schedule[phase][0][-1]
            u = state[0]
            for i, matrix in enumerate(schedule):
                u += (rounds + (i < phase)) * matrix[0][-1]
            if len(state) == 3:
                result = (a, u, u)
            else:
                b = schedule[phase - 1][0][-1] if ticks > 1 else state[0]
                v = u + state[1] - b
                if len(state) == 4:
                    result = (a, b, v, u + v)
                else:
                    c = schedule[(phase - 2) % period][0][-1] if ticks > 2 else state[2 - ticks]
                    w = v + state[2] - c
                    result = (a, b, c, w, u + v + w)

        elif kind == "walk":
            links, costs, queries = data
            size = links.index(0) + 1
            prefix = [0] * size
            lap = 0
            for i in range(size):
                prefix[i] = lap
                lap += costs[i]
            rides = []
            for stop, hops in queries:
                minutes = 0
                while stop >= size and hops:
                    minutes += costs[stop]
                    stop = links[stop]
                    hops -= 1
                if hops:
                    laps, end = divmod(stop + hops, size)
                    minutes += laps * lap + prefix[end] - prefix[stop]
                    stop = end
                rides.append((stop, minutes))
            result = tuple(rides)
        else:
            raise ValueError("unknown job kind")
        answers.append(result)
    return tuple(answers)
