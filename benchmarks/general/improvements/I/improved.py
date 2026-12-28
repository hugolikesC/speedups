"""Approval after point replacements, using two generations of edits."""


def _fits(page):
    for line in page:
        size = len(line)
        if size > 56:
            return False
        tab = b"\t" if type(line) is bytes else "\t"
        if size + 7 * line.count(tab) > 56 and len(line.expandtabs(8)) > 56:
            return False
    return True


def _covered(plan):
    balance, changes = plan
    if balance < 0:
        return False
    for delta in changes:
        balance += delta
        if balance < 0:
            return False
    return True


def _ink(tile):
    return tile.count(b"#") * 4 <= len(tile) * 3


def approvals(test, initial, edits):
    """Report the conjunction of stable, independent item predicates."""
    unseen = enumerate(initial)
    failed = None
    for key, value in unseen:
        if not test(value):
            failed = key
            break

    pending = {}
    writes = pending

    def take():
        # The initial suffix occupies no dictionary slots. Each newer
        # replacement of an unread position shadows the initial version.
        pair = next(unseen, None)
        if pair is not None:
            index, original = pair
            return index, pending.pop(index, original)
        if pending:
            return pending.popitem()
        return None

    fresh = False
    allowance = None
    replies = [failed is None]
    for key, value in edits:
        if failed is None:
            if test(value):
                replies.append(True)
                continue
            failed = key
            fresh = True
        elif key != failed:
            writes[key] = value
        else:
            if writes is not pending:
                # The dictionaries separate versions by age. Only consider
                # a candidate that survived a whole interval between retries.
                pair = take()
                while pair is not None and pair[0] in writes:
                    pair = take()
                if pair is not None:
                    other, candidate = pair
                    if not test(candidate):
                        # The old blocker's new value is still untested. Give
                        # it priority among the older pending slots in case
                        # the direction of the transfer should reverse.
                        pending[key] = value
                        failed = other
                        allowance = None
                        replies.append(False)
                        continue
                    if allowance is not None:
                        allowance -= 1
            passed = test(value)
            if writes is not pending:
                # Keep older survivors ahead of newer distractions until
                # the repair succeeds or the probe allowance is exhausted.
                if not pending:
                    pending = writes
                elif passed or allowance == 0:
                    pending.update(writes)
                    writes = pending

            if not passed:
                fresh = False
                if allowance is None:
                    # Cap passing speculative probes during one failure.
                    allowance = max(1, len(pending))
                if allowance and writes is pending:
                    writes = {}
            else:
                allowance = None
                if fresh and pending:
                    # A failure reached from approval started with an empty
                    # dictionary. Try its first dirty slot once.
                    other = next(iter(pending))
                    pair = other, pending.pop(other)
                else:
                    pair = take()
                fresh = False
                while pair is not None:
                    other, candidate = pair
                    if not test(candidate):
                        failed = other
                        break
                    pair = take()
                else:
                    failed = None
                    pending.clear()
        replies.append(failed is None)
    return tuple(replies)


def _labels(initial, edits):
    """Keep one missing position inline, spilling additional ones to a set."""
    failed = None
    extra = set()
    for key, value in enumerate(initial):
        if not value:
            if failed is None:
                failed = key
            else:
                extra.add(key)
    replies = [failed is None]
    for key, value in edits:
        if value:
            if key == failed:
                failed = extra.pop() if extra else None
            elif extra:
                extra.discard(key)
        elif failed is None:
            failed = key
        elif key != failed:
            extra.add(key)
        replies.append(failed is None)
    return tuple(replies)


def improved(payload):
    operation, initial, edits = payload
    if operation == "label":
        return _labels(initial, edits)
    if operation == "board":
        test = _fits
    elif operation == "stock":
        test = _covered
    elif operation == "ink":
        test = _ink
    else:
        raise ValueError("unknown operation")
    return approvals(test, initial, edits)
