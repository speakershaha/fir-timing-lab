"""Run one controlled hold check. Only the edge-aware result sets timing status."""
import argparse
from model import example, margins, mixed_edge_bug, propagate
from oracle import crosscheck


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--uncertainty", type=int, default=10, metavar="PS")
    p.add_argument("--buffer", action="store_true", help="insert a synthetic delay stage")
    p.add_argument("--trace", action="store_true", help="show all retained witnesses")
    args = p.parse_args()
    u = args.uncertainty
    if u < 0:
        p.error("uncertainty must be nonnegative")
    graph = example(args.buffer)
    states = propagate(graph)
    slacks = margins(graph, states, u)
    try:
        count = crosscheck(graph, u, states, slacks)
    except ValueError as err:
        p.exit(3, f"{err}\n")
    worst = min(slacks, key=slacks.get)
    print(f"uncertainty={u} ps   buffer={args.buffer}   oracle=agree ({count} transitions)")
    print(f"mixed-edge control (wrong) {mixed_edge_bug(graph, states, u):+d} ps")
    for k in sorted(states, key=slacks.get):
        if not args.trace and k != worst:
            continue
        path = " -> ".join(f"{n}:{e}({t},{s})" for n, e, t, s in states[k].path)
        hold = states[k].arrival - u - slacks[k]
        print(f"{path}   hold={hold}   slack={slacks[k]:+d} ps")
    failed = slacks[worst] < 0
    print(f"{'FAIL' if failed else 'PASS'}   worst hold slack {slacks[worst]:+d} ps")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
