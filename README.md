# Prop Desk: a trading research lab that mostly says no

[![Tests](https://github.com/gabinebyklein/prop-desk/actions/workflows/tests.yml/badge.svg)](https://github.com/gabinebyklein/prop-desk/actions/workflows/tests.yml) · [Version française](README.fr.md)

Prop Desk looks for intraday trading strategies, tests them, and above all **rejects** them. It then measures what each prop firm challenge is worth, exact rules included. The bot stays on paper until a strategy passes the whole protocol.

Claude agents propose and criticise hypotheses. Deterministic Python code tests and decides. **No agent can change a verdict or place an order.**

**[See the project page](https://prop-desk-drab.vercel.app)** (in French)

![Prop Desk](captures/accueil.jpg)

## Status on 22 December 2026

**38 trials counted, 0 validated edge.** 7 show a real effect before costs; none passes the threshold after costs.

![Results: 38 trials, none survives costs](captures/resultats.jpg)

- **Late-session momentum is real on volatile days** (+0.20 R before costs, predicted in writing beforehand), but costs make it unprofitable.
- **Overnight drift is real on the Nasdaq and S&P 500** (+0.19 R before costs, positive 5 years out of 5), and futures costs eat it.
- **A published result was corrected**: "a coin flip passes the FTMO 2-Step 32% of the time" rested on a single draw. Over 50 draws it is about 25%, and a trader who chains 10 attempts has a median result of −$1,821.

## What stops the lab from fooling itself

| Safeguard | Where |
|---|---|
| **Pre-registration**: rules, markets, periods and decision criterion are written before the test and frozen with a sha256 hash | `desk/labo.py`, `labo/prereg/` |
| **Protected periods**: exploration 2010-2014, construction 2015-2019, validation 2020-2023 (opened once), final test from 2024 (locked) | `labo/plan.toml` |
| **Chained registry**: each trial carries the hash of the previous one, so an edited line breaks the chain | `labo/registre-public.jsonl` |
| **Verdicts by code only**: a hand-written verdict is refused | `desk/portes.py` |
| **Suitable statistics**: stationary block bootstrap, Romano-Wolf, Benjamini-Yekutieli, Deflated Sharpe Ratio, PBO | `desk/stats.py` |
| **Realistic costs**: a strategy that cannot mathematically cover its costs is rejected at once | `desk/couts.py` |

## Who does what

- **Me** (Gabin Eby Klein, first-year management student at iaelyon, Lyon): direction, approval of every experiment and expense, final call when audits disagree.
- **The AI agents (Claude)**: code and tests, reading papers, cross-review. They are separate agents of the same model, not independent auditors.
- **The code**: the verdict.

## Prop firm rule engine

`desk/regles.py` simulates an account trade by trade, open losses included: fixed or trailing maximum loss, daily loss, consistency rule, minimum days, contract caps, payouts. Each firm has a sheet in `firmes/*.toml` with its official pages and reading date. If a rule is unknown, the simulator refuses to run rather than guess.

## Public and private

The test engine, the judge, the simulator, the automated tests and the rejected trials are public. Current ideas, sensitive settings and the full registry are private. Recent code lives on a private working branch; `main` publishes the page, the project status and the earlier engine.

## Run it

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
outils/telecharger.sh              # Nasdaq 100 minute data (free, not redistributable)
python -m desk bot --jours 5       # the example bot replays 5 sessions, on paper
pytest                             # tests; those that need price data are skipped without it
```

Going further (in French): [full README](README.fr.md) · [decisions](DECISIONS.md) · [experiments](EXPERIMENTS.md) · [status](STATUS.md)

## Limits

- Free index and currency data (bid prices, no volume): any positive result would have to be confirmed on futures.
- Prop firms change their rules often.
- Broker connections have not been tested with a real account.

---

Designed with Claude (Claude Code). All rights reserved, free to read: see [LICENSE](LICENSE). **Not investment advice.**
