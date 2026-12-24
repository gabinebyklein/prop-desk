# Prop Desk: a trading research lab that mostly says no

[![Tests](https://github.com/gabinebyklein/prop-desk/actions/workflows/tests.yml/badge.svg)](https://github.com/gabinebyklein/prop-desk/actions/workflows/tests.yml) · [Version française](README.fr.md)

Prop Desk tests trading ideas and rejects the ones that do not hold up. It also simulates prop firm challenges, to measure how much of a pass is luck.

> **Result so far: no profitable strategy has been demonstrated.** 18 public strategies, then 38 variants in the lab. None is validated once costs are counted.

Personal project by Gabin Eby Klein, first-year management student at iaelyon (Lyon, France). Started in November 2026.

**[See the project page](https://prop-desk-drab.vercel.app)** (in French)

![Prop Desk home page, in French](captures/accueil.jpg)

## The problem

Try enough settings and you will always find a beautiful curve. It proves nothing. Prop Desk keeps two questions apart:

1. **Does this strategy have a real edge?** The lab answers, with rules written before the test.
2. **How would it fare under a prop firm's rules?** The simulator answers. A prop firm sells an evaluation: reach a profit target without breaching a maximum loss.

## How it works

```mermaid
flowchart LR
  A[Rule written and frozen] --> B[Data and period checks]
  B --> C[Backtest, costs included]
  C --> D[Statistical tests]
  D --> E{Verdict by code}
  E --> F[Trial registry, failures included]
  G[Invented paths] --> H[Challenge simulator]
  R[Official rules, dated] --> H
  H --> I[Odds, losses, costs]
```

| Part | Role | Code |
|---|---|---|
| Lab | freezes the rule, protects the periods, counts every lab trial | `desk/labo.py` |
| Statistics | separates a real effect from luck | `desk/stats.py` |
| Gates | gives the verdict; a hand-written verdict is refused | `desk/portes.py` |
| Firm rules | maximum loss, consistency, payouts, contract limits | `desk/regles.py`, `firmes/` |
| Simulator | replays thousands of attempts | `desk/challenge.py`, `desk/trajectoires.py` |

## Try the demo

Python 3.11 or later. No market data to download.

```bash
git clone https://github.com/gabinebyklein/prop-desk.git && cd prop-desk
python3.12 -m venv .venv          # or any Python from 3.11
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m desk.demo_challenge
```

One to two minutes later, `demo/challenge/` contains a report, a chart and the raw results (in French). The same seed gives the same files.

![Invented account paths under the maximum loss rule](demo/challenge/trajectoires.svg)

**These paths are invented.** They are neither real prices nor performance.

To run the tests: `.venv/bin/python -m pytest -q`. Tests that need price data are skipped without it.

## Results

**Research, on real 2010-2019 data**

| Step | Result |
|---|---|
| 18 public strategies (Nasdaq), with an earlier and simpler version of the protocol | 18 rejected |
| 38 variants in the lab (Nasdaq, S&P 500, gold, euro-dollar) | 7 show an effect before costs, 0 validated |

Those 7 variants come from only two effects: an overnight rise on US indices, and a late-session trend on volatile days. Costs wipe them out.

![Results of the 38 variants, in French](captures/resultats.jpg)

**Simulation, on invented paths** (LucidFlex 50K account, 0.5% risk per trade, 10,000 attempts per case)

| | No edge | Sharpe ratio of 1 |
|---|---|---|
| Passes the evaluation | 16% | 39% |
| Gets at least one payout | 7% | 26% |

Someone with no edge passes at least once in ten independent attempts 83% of the time. **Passing one evaluation therefore proves very little.**

## Who does what

- **Me**: goals, project rules, which experiments are allowed to run, decisions.
- **AI agents (Claude)**: most of the code and tests, and cross-review. A separate agent reviews important changes. This is not an independent audit.
- **The code**: the verdict.

## Public and private

The test engine, the judge, the simulator, the rejected trials and part of the automated tests are public. Current ideas, sensitive settings and the full registry are private. The most recent lab code, with about 2,750 automated tests, stays on a private working branch.

## Limits

- **Earlier trials.** A separate automated search had already tried more than 1.6 million rules on the Nasdaq from 2020 to 2026. Its only two candidates, replayed here, did not replicate. Those rules are not part of the 38 variants, and these years are no longer fresh for the Nasdaq.
- **Low power.** With the project's rules, it would take about 23 years of results, in the most favourable case, to have an 80% chance of confirming a Sharpe ratio of 1. Validating nothing does not prove there is nothing.
- Free data (indices, gold, currencies), no real futures contracts. Costs are estimated, not measured.
- The simulator is simple: constant volatility, fixed costs, usually one trade per day. The official evaluation price and the exact moment the maximum loss triggers are still to be confirmed.
- An older measurement on historical data gave a 1 to 12% pass rate without an edge, against 10 to 20% here depending on risk. The gap is not explained, so the earlier claim that LucidFlex has no "lottery value" is withdrawn.
- The registry makes changes visible once they are recorded in git. Before that, a line can still be edited.
- No real money has been used. Broker connections have not been tested with a real account.

Going further (in French): [case study](ETUDE-DE-CAS.md) · [experiments](EXPERIMENTS.md) · [decisions](DECISIONS.md)

---

Built with Claude (Claude Code). All rights reserved, free to read: see [LICENSE](LICENSE). Not affiliated with the firms mentioned. **Not investment advice.**
