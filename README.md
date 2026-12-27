# FIR timing lab

**Can a hold violation disappear without changing the circuit?** On a synthetic ready path into a FIR controller, mixing opposite edges reports **−3 ps**. Following the data transition through the inverting arc gives **+2 ps**. Increase the hold uncertainty from 10 to 13 ps and that same path really does fail in the model, at **−1 ps**.

[中文快速上手](QUICKSTART.zh.md) · Python 3.10+ · Standard library only · No downloads

```sh
python -B lab.py --trace
python -B -m unittest -v
```

![Hold slack in ps. At 10 ps the mixed and paired results are −3 and +2. At 13 ps they are −6 and −1. Adding a delay stage gives −1 and +4.](hold.svg)

## Reproduce the failure

Run each command separately. The first returns exit code 1 on purpose.

```sh
python -B lab.py --uncertainty 13 --trace
python -B lab.py --uncertainty 13 --buffer --trace
```

The second command inserts a synthetic positive-unate stage on the ready branch and reports **+4 ps**. The stage adds 5 ps to the limiting transition. A real buffer also changes load, slew, setup timing and power. This exercise evaluates only the modeled hold effect.

## Check the arithmetic

```text
ready ──[optional pad]──(−)── grant ──(+)──┐
                                           merge ──(+)── D
enable ───────────────────────────────(+)──┘
```

All quantities are integer picoseconds. A trace such as `grant:fall(5,4)` means a falling transition at 5 ps with 4 ps slew. Input arrivals start at zero. Each arc marked (−) flips the transition. Each (+) preserves it. Use the **output** edge to select the corresponding entry in each (rise, fall) pair in [the fixture](model.py).

```text
step         = floor(input_slew / 2)
arrival_out  = arrival_in + delay_base[output_edge] + step
slew_out     = slew_base[output_edge] + step
hold         = hold_base[D_edge] + floor(D_slew / 2)
slack        = arrival_D - hold - uncertainty
```

The capture clock is fixed at time zero. The hold base is 8 ps for a rising D and 3 ps for a falling D. With 10 ps uncertainty, the four transitions are:

| Launch | D edge | Arrival | Slew | Hold | Slack |
|---|---|---:|---:|---:|---:|
| ready ↑ | ↓ | 17 | 4 | 5 | **+2** |
| ready ↓ | ↑ | 29 | 8 | 12 | +7 |
| enable ↑ | ↑ | 30 | 7 | 11 | +9 |
| enable ↓ | ↓ | 29 | 6 | 6 | +13 |

For ready ↑, the cumulative arrivals are 0 → 5 → 11 → 17. The hold check is 17 − (3 + 2) − 10 = +2. The deliberately faulty control independently takes the earliest arrival, shortest slew and largest hold base. It applies the rising base to the falling event and computes 17 − (8 + 2) − 10 = −3. No such paired transition exists here.

## Why keep the slew?

Even two **rising** transitions can reverse the ranking. At zero uncertainty, (arrival 12, slew 4) gives +2 ps, while (arrival 14, slew 16) gives −2 ps. Keeping just the earliest rising arrival would hide the failure. See [the counterexample test](test_lab.py).

- [Forward solver](model.py) processes the acyclic graph in topological order. At each node it retains the earliest arrival **for each edge and exact slew** with its complete path. In this model, all later increments depend only on that key. A later arrival with the same key cannot reduce hold slack.
- [Exhaustive checker](oracle.py) walks backward from D, enumerates every structural route and both launch polarities, derives edge parity from inversion counts, then sums delays. It shares the input records but no propagation or timing functions with the solver. It checks all terminal keys, arrivals and margins. Enumeration is intended for tiny graphs.
- [Tests](test_lab.py) pin hand-calculated traces, check the zero boundary, reject a corrupted noncritical result and compare both algorithms on 128 deterministic DAGs with seed `41603`. The comparison can detect implementation disagreements. It cannot validate the physical assumptions the algorithms share.

## Interface and figure

`--uncertainty PS` accepts a nonnegative integer (default 10). `--buffer` adds the stage. `--trace` lists retained endpoint witnesses, sorted by slack. For the lab command, exit 0 means minimum paired slack ≥ 0, 1 means negative slack, 2 means invalid arguments and 3 means an oracle disagreement. The mixed-edge control never sets the verdict.

```sh
python -B figure.py --check
python -B figure.py
```

The first checks the supplied SVG against recomputed results. The second regenerates it locally. The workflow is configured to run the tests and figure check with read-only repository permissions. It has not run on GitHub.

## Scope and authorship

The numbers, graph and timing rules are invented for teaching. The FIR context is a control-path example. There is no filter datapath, Liberty or PDK input, physical layout, extracted interconnect, conditional arc analysis, clock-tree model or hardware measurement. This is an algorithm cross-check, with no independent STA tool or signoff claim.

AI generated the example, implementation, tests, documentation and figure, and ran the local CPU checks. Independently reviewed and verified by the project author. No third-party models or datasets are bundled. A distribution license has not been selected.
