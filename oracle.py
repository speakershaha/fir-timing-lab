"""Exhaust all structural paths and both launch polarities on tiny, valid DAGs.

This module deliberately does not import the forward solver, its edge logic,
its timing functions or its state keys. It consumes only the input records.
"""
from itertools import accumulate
from operator import xor


def enumerate_paths(g, uncertainty):
    def backward(end, suffix):
        if end in g.inputs:
            yield end, suffix
            return
        for link in g.arcs:
            if link.dst == end:
                yield from backward(link.src, (link,) + suffix)

    for source, route in backward(g.sink, ()):
        inversions = [int(a.sense == "-") for a in route]
        parity = list(accumulate(inversions, xor))
        for initial in (0, 1):
            widths = [g.inputs[source][initial]]
            delays = []
            for a, flip in zip(route, parity):
                index = (initial + flip) % 2
                half, _ = divmod(widths[-1], 2)
                delays.append(half + a.delay[index])
                widths.append(half + a.slew[index])
            final = (initial + sum(inversions)) % 2
            arrival = sum(delays)
            cost = g.hold[final] + divmod(widths[-1], 2)[0] + uncertainty
            yield ("rise", "fall")[final], widths[-1], arrival, arrival - cost


def crosscheck(graph, uncertainty, states, slacks):
    """Check every reachable terminal key and slack, not only the worst one."""
    rows = list(enumerate_paths(graph, uncertainty))
    expected = {}
    for edge, slew, arrival, slack in rows:
        k = edge, slew
        if k not in expected or arrival < expected[k][0]:
            expected[k] = arrival, slack
    if states.keys() != slacks.keys():
        raise ValueError("oracle mismatch: incomplete terminal margins")
    got = {k: (s.arrival, slacks[k]) for k, s in states.items()}
    if not rows or got != expected:
        raise ValueError(f"oracle mismatch: {expected=} {got=}")
    return len(rows)
