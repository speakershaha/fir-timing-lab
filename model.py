"""A synthetic hold model in integer ps. Edge pairs are (rise, fall)."""
from dataclasses import dataclass
from graphlib import TopologicalSorter


@dataclass(frozen=True)
class Arc:
    src: str
    dst: str
    sense: str
    delay: tuple[int, int]
    slew: tuple[int, int]


@dataclass(frozen=True)
class Graph:
    inputs: dict[str, tuple[int, int]]  # initial slew, arrival is zero
    arcs: tuple[Arc, ...]
    hold: tuple[int, int]
    sink: str = "D"


def example(buffered=False):
    # A ready signal competes with a second input at a toy FIR control register.
    start = "pad" if buffered else "ready"
    extra = (Arc("ready", "pad", "+", (3, 3), (2, 3)),) if buffered else ()
    return Graph({"ready": (4, 6), "enable": (8, 8)}, extra + (
        Arc(start, "grant", "-", (8, 3), (5, 2)),
        Arc("grant", "merge", "+", (5, 4), (4, 2)),
        Arc("enable", "merge", "+", (18, 17), (2, 4)),
        Arc("merge", "D", "+", (5, 4), (4, 2)),
    ), (8, 3))


@dataclass(frozen=True, order=True)
class State:
    arrival: int
    path: tuple[tuple[str, str, int, int], ...]  # node, edge, arrival, slew


def propagate(graph):
    """Minimum arrival by (edge, slew), retaining a complete witness."""
    parents = {name: [] for name in graph.inputs}
    for arc in graph.arcs:
        if arc.sense not in ("+", "-") or arc.dst in graph.inputs:
            raise ValueError(f"invalid arc {arc}")
        parents.setdefault(arc.dst, []).append(arc)
    if graph.sink not in parents or graph.sink in graph.inputs:
        raise ValueError("missing capture endpoint")
    order = TopologicalSorter({n: [a.src for a in arcs] for n, arcs in parents.items()})
    states = {}
    for node in order.static_order():
        if node not in parents:
            raise ValueError(f"undriven node {node}")
        here = states[node] = {}
        if node in graph.inputs:
            for edge, slew in zip(("rise", "fall"), graph.inputs[node]):
                here[edge, slew] = State(0, ((node, edge, 0, slew),))
        for arc in parents[node]:
            for (edge, slew), prev in states[arc.src].items():
                out = edge if arc.sense == "+" else {"rise": "fall", "fall": "rise"}[edge]
                i = 0 if out == "rise" else 1
                end = prev.arrival + arc.delay[i] + slew // 2
                new_slew = arc.slew[i] + slew // 2
                candidate = State(end, prev.path + ((node, out, end, new_slew),))
                key = out, new_slew
                # Future increments depend only on this key, so earlier dominates.
                if key not in here or candidate < here[key]:
                    here[key] = candidate
    return states[graph.sink]


def margins(graph, states, uncertainty):
    result = {}
    for key, state in states.items():
        edge, slew = key
        hold = graph.hold[0 if edge == "rise" else 1] + slew // 2
        result[key] = state.arrival - hold - uncertainty
    return result


def mixed_edge_bug(graph, states, uncertainty):
    """Deliberately wrong control. Pair fastest arrival with largest edge check."""
    first = min(v.arrival for v in states.values())
    shortest = min(slew for _, slew in states)
    return first - (max(graph.hold) + shortest // 2) - uncertainty
