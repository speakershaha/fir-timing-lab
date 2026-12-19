import random
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import lab
from model import Arc, Graph, example, margins, mixed_edge_bug, propagate
from oracle import crosscheck


class TimingTests(unittest.TestCase):
    def test_reversal_and_zero(self):
        for pad, u, wrong, correct in (
            (False, 10, -3, 2), (False, 12, -5, 0),
            (False, 13, -6, -1), (True, 13, -1, 4)
        ):
            g = example(pad)
            states = propagate(g)
            slacks = margins(g, states, u)
            self.assertEqual(4, crosscheck(g, u, states, slacks))
            self.assertEqual(correct, min(slacks.values()))
            self.assertEqual(wrong, mixed_edge_bug(g, states, u))

    def test_negative_arc_and_path(self):
        g = example()
        states = propagate(g)
        self.assertEqual(states["fall", 4].path, (
            ("ready", "rise", 0, 4), ("grant", "fall", 5, 4),
            ("merge", "fall", 11, 4), ("D", "fall", 17, 4)))
        self.assertEqual(states["rise", 8].path, (
            ("ready", "fall", 0, 6), ("grant", "rise", 11, 8),
            ("merge", "rise", 20, 8), ("D", "rise", 29, 8)))
        self.assertEqual(margins(g, states, 10),
                         {("fall", 4): 2, ("rise", 8): 7, ("rise", 7): 9, ("fall", 6): 13})

    def test_earliest_per_polarity_is_insufficient(self):
        g = Graph({"a": (4, 4), "b": (4, 4)}, (
            Arc("a", "D", "+", (10, 30), (2, 2)),
            Arc("b", "D", "+", (12, 30), (14, 2)),
        ), (8, 3))
        states = propagate(g)
        slacks = margins(g, states, 0)
        self.assertEqual(crosscheck(g, 0, states, slacks), 4)
        self.assertEqual(len(states), 3)  # fall states share a slew
        self.assertEqual((states["rise", 4].arrival, slacks["rise", 4]), (12, 2))
        self.assertEqual((states["rise", 16].arrival, slacks["rise", 16]), (14, -2))

    def test_exhaustive_crosscheck_on_seeded_dags(self):
        rng = random.Random(41603)
        def pair():
            return rng.randint(1, 19), rng.randint(1, 19)
        for i in range(128):
            with self.subTest(case=i):
                arcs = []
                nodes = ["a", "b"]
                for dest in ("p", "q", "r", "s", "D"):
                    sources = [nodes[-1]] + rng.sample(nodes[:-1], rng.randint(1, min(2, len(nodes)-1)))
                    for src in sources:
                        arcs.append(Arc(src, dest, rng.choice("+-"), pair(), pair()))
                    nodes.append(dest)
                rng.shuffle(arcs)
                g = Graph({"a": pair(), "b": pair()}, tuple(arcs), pair())
                states = propagate(g)
                u = rng.randrange(40)
                crosscheck(g, u, states, margins(g, states, u))

    def test_oracle_rejects_corrupted_noncritical_margin(self):
        g = example()
        states = propagate(g)
        slacks = margins(g, states, 10)
        slacks["rise", 8] += 1
        with self.assertRaisesRegex(ValueError, "oracle mismatch"):
            crosscheck(g, 10, states, slacks)

    def test_bad_graphs(self):
        for src, sense in (("D", "+"), ("missing", "-"), ("a", "?")):
            with self.assertRaises(ValueError):
                propagate(Graph({"a": (2, 2)}, (Arc(src, "D", sense, (1, 1), (1, 1)),), (1, 1)))

    def test_cli(self):
        for args, code, msg in [
            ([], 0, "PASS   worst hold slack +2 ps"),
            (["--uncertainty", "12"], 0, "slack +0 ps"),
            (["--uncertainty", "13"], 1, "FAIL   worst hold slack -1 ps"),
            (["--uncertainty", "13", "--buffer"], 0, "slack +4 ps"),
            (["--uncertainty", "-1"], 2, "nonnegative"),
        ]:
            proc = subprocess.run([sys.executable, "-B", str(Path(lab.__file__)), *args],
                                  capture_output=True, text=True)
            self.assertEqual(code, proc.returncode)
            self.assertIn(msg, proc.stdout + proc.stderr)

    def test_cli_refuses_oracle_disagreement(self):
        with patch.object(sys, "argv", ["lab.py"]), patch.object(lab, "crosscheck", side_effect=ValueError("mutant")), \
                patch.object(sys, "stderr"), self.assertRaises(SystemExit) as err:
            lab.main()
        self.assertEqual(err.exception.code, 3)


if __name__ == "__main__":
    unittest.main()
