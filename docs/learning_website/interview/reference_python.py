"""Reviewed solutions for the six original local exercises, standard library only."""

import heapq
from collections import deque
from decimal import Decimal, InvalidOperation, localcontext


def py01(number):
    """Count one-bits of a nonnegative integer; no implicit unsigned width."""
    if type(number) is not int or number < 0:
        raise ValueError("Require a nonnegative integer")
    answer = 0
    while number:
        number &= number - 1
        answer += 1
    return answer


def py02(rows):
    """Keep the first delivery per immutable ID; conflicting raw payloads fail."""
    seen = {}
    result = []
    for row in rows:
        identity = row["id"]
        if identity in seen:
            if seen[identity] != row:
                raise ValueError("Immutable ID conflict")
        else:
            seen[identity] = row.copy()
            result.append(row.copy())
    return result


def py03(arguments):
    """Count nonempty contiguous intervals, including inputs with negative values."""
    counts = {0: 1}
    prefix = answer = 0
    for value in arguments["values"]:
        prefix += value
        answer += counts.get(prefix - arguments["k"], 0)
        counts[prefix] = counts.get(prefix, 0) + 1
    return answer


def py04(arguments):
    """Top-k values with multiplicity and an explicit descending output order."""
    k = arguments["k"]
    if k <= 0:
        return []
    heap = []
    for value in arguments["values"]:
        heapq.heappush(heap, value)
        if len(heap) > k:
            heapq.heappop(heap)
    return sorted(heap, reverse=True)


def py05(arguments):
    """Directed unweighted distances; mark nodes on enqueue, not on dequeue."""
    graph, start = arguments["graph"], arguments["start"]
    queue, distance = deque([start]), {start: 0}
    while queue:
        node = queue.popleft()
        for neighbor in graph.get(node, []):
            if neighbor not in distance:
                distance[neighbor] = distance[node] + 1
                queue.append(neighbor)
    return distance


def py06(values):
    """Exact total for <=1000 nonnegative decimal strings fitting (28,21)."""
    with localcontext() as context:
        context.prec = 50
        total = Decimal(0)
        for text in values:
            if not isinstance(text, str):
                raise ValueError("Price must be source text")  # noqa: TRY004 - exercise verdict contract
            try:
                value = Decimal(text)
                if (
                    not value.is_finite()
                    or value < 0
                    or value >= Decimal(10000000)
                    or value != value.quantize(Decimal("1e-21"))
                ):
                    raise ValueError("Price outside the exercise contract")
            except InvalidOperation as error:
                raise ValueError("Invalid decimal text") from error
            total += value
        return format(total, "f")
