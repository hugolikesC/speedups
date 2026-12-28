"""Failure-preserving simplifications with an explicit replay budget."""
from copy import deepcopy


class Exhausted(Exception):
    pass


def category(problem):
    return problem["phase"], problem["op"], problem["kind"]


def shrink(case, issue, run, budget=180):
    current, problem, left = case, issue, budget
    minimal = False

    def keep(new):
        nonlocal current, problem, left
        if left == 0:
            raise Exhausted
        left -= 1
        found = run(new)
        if found is not None and category(found) == category(issue):
            current, problem = new, found
            return True
        return False

    def chunks(size, remove):
        groups = 1
        while size():
            n = size()
            width = (n+groups-1)//groups
            for a in range(0, n, width):
                new = remove(a, min(n, a+width))
                if new is not None and keep(new):
                    groups = max(1, groups-1)
                    break
            else:
                if width == 1:
                    return
                groups = min(n, 2*groups)

    def remove_ops(a, b):
        return dict(current, ops=current["ops"][:a] + current["ops"][b:])

    def remove_items(a, b):
        new = deepcopy(current)
        del new["items"][a:b]
        n = len(new["items"])

        def index(i):
            return i - max(0, min(i-a, b-a))

        for call in new["ops"]:
            if call[1] == "query":
                call[2], call[3] = index(call[2]), index(call[3])
            elif call[1] == "repeat":
                if not n:
                    return None
                call[2] = min(n-1, index(call[2]))
            elif call[1] == "edit":
                if not n and call[2]:
                    return None
                for edit in call[2]:
                    edit[0] = min(n-1, index(edit[0]))
        return new

    try:
        seen = issue["at"] + 1
        if issue["phase"] != "retained" and seen < len(current["ops"]):
            keep(remove_ops(seen, len(current["ops"])))
        chunks(lambda: len(current["ops"]), remove_ops)
        for i, call in enumerate(current["ops"]):
            if call[1] == "edit":
                def drop(a, b):
                    new = deepcopy(current)
                    del new["ops"][i][2][a:b]
                    return new
                chunks(lambda: len(current["ops"][i][2]), drop)
        chunks(lambda: len(current["items"]), remove_items)
        for key, target in (("width", 1), ("salt", 0), ("lanes", 1), ("states", 1)):
            if current[key] != target:
                new = deepcopy(current)
                new[key] = target
                for call in new["ops"]:
                    if key == "lanes":
                        call[0] = 0
                    if key == "states" and len(call) == 5:
                        call[4] = 0
                keep(new)
        for i, call in enumerate(current["ops"]):
            if call[1] != "repeat":
                continue
            for small in (0, 1, 2, 3, 7, 8, 16, 64):
                if call[3] <= small:
                    break
                new = deepcopy(current)
                new["ops"][i][3] = small
                if keep(new):
                    break
        if any(current["items"]):
            keep(dict(current, items=[0]*len(current["items"])))
        # A fresh pass is required after changing coordinates or arguments.
        while True:
            for i in range(len(current["ops"])):
                if keep(remove_ops(i, i+1)):
                    break
            else:
                minimal = True
                break
    except Exhausted:
        pass
    return dict(case=current, issue=problem, simplification_replays=budget-left,
                one_operation_minimal=minimal, original_ops=len(case["ops"]),
                original_items=len(case["items"]))
