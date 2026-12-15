# FullHouse Poker Bot

100 bb per player, button posts 0.5 bb, big blind posts 1 bb, no rake. Python 3.12 with compiled NumPy/Numba kernels. See [REPORT.md](REPORT.md) for measured performance, including a paired comparison against the previous version. The repository includes source, tests, configuration and evaluation reports. Generate the card tables, trained checkpoints and match results locally.

## Run from this directory

Use a fresh virtual environment. On Windows replace python with the path to your Python 3.12 executable if needed.

```sh
python -m pip install -r requirements.txt
python -m unittest tests.test_engine tests.test_base tests.test_cards tests.test_kuhn -v
python -m eval.profile
python -m eval.cost
```

The first run includes JIT compilation. After source or config changes, set NUMBA_CACHE_DIR to a **new empty directory** before starting Python. Numba may otherwise reuse code compiled with older imported functions or global constants. On PowerShell use `$env:NUMBA_CACHE_DIR = Join-Path $env:TEMP ([guid]::NewGuid().ToString())`. Keep the supplied files together. The audit tests require generated scores and strategies.

## Build the bot before first use

Run these commands from the repository root in order. The two CFR runs train locally and use multiple CPU processes. The first creates `blueprint.npz` and the second uses it to train `history.npz`.

```sh
python -m abstraction.cards
python -m abstraction.matchups
python -m cfr.holdem
python -m cfr.history
```

You can now use the bot. The full test suite also audits saved matches. To generate those files and run all tests, use the following commands after training. These experiments simulate millions of hands.

```sh
python -m eval.ladder
python -m eval.compare
python -m eval.generalise
python -m eval.probes
python -m eval.restricted
python -m cfr.arena
python -m eval.arena_ladder
python -m eval.arena_restricted
python -m eval.arena_probe
python -m eval.arena_online
python -m unittest discover -v
```

## Plug in a bot

```python
from bots.solver import Bot
from engine import INITIAL, View, step

bot = Bot(mode=2, seconds=0, seed=7421)
s = INITIAL
action = bot.act(View(s, (12, 25), (), ()))
s = step(s, action)
print(action, s)
```

Create one instance per opponent. The default `Bot(mode=2, seconds=0)` for fixed-work evaluation uses the new opponent conditioning with the third release's history checkpoint. The constructor defaults to a one-second soft budget when seconds is omitted. Pass `adversarial=True` to try the experimental self-play checkpoint. Mode 0 uses the selected blueprint alone. Mode 1 uses solving with population priors. Mode 2 also learns from the opponent. All three modes keep the same solver family when the opponent raises frequently. For the original comparison control use `from bots.v3 import Bot`.

Nonempty histories must reconstruct the supplied state. Missing histories are accepted for compatibility but discard the evidence from prior actions. Pass all public actions so far as the fourth View field. After a completed hand call `bot.observe(tuple(history), seat)` once for mode 2. In an external server reconstruct the public state by replaying actions with step. Use integers throughout.

* Cards are 0–51. Rank is card modulo 13, from deuce to ace. Suit is integer division by 13. The engine deals two cards for seat 0, two for seat 1, then five board cards. Reveal 0, 3, 4 or 5 board cards. Never send hidden cards to act.
* Seat 0 is always the button and acts first preflop. Seat 1 acts first after the flop. Swap player identities between hands.
* State holds cumulative contributions for each seat, actor, street (0 through 3, terminal 4), street action count, last full increment, and fold winner plus one (0 otherwise). One chip is half a big blind. Pot is the sum of contributions. Remaining stacks equal 200 minus each contribution.
* Actions are −1 for fold, 0 for check/call or a positive **total hand commitment** after a bet or raise. Add the player's prior street contributions to a server's street raise-to amount. limits returns cost and minimum new total, with zero minimum when raising is closed. payoff gives net bb for seat 0.
* A zero time budget runs fixed work for repeatability. Positive seconds set a soft sampling deadline on postflop decisions. Warm up the chosen mode before enforcing deadlines. Compilation, a final sampling batch, solving and scheduling can overrun the deadline. Timed sampling varies by machine.

## Conditional ranges and adversarial training

`bots/conditioning.py` counts opportunities, bets, sizing bins and overbets by street, separately for first raises and re-raises. The preflop likelihood and postflop Monte Carlo weights use these frequencies with smoothing. The last exploit adjustment transfers at most 0.18 probability mass. The limit applies after range conditioning and solving. Keep the public history complete and call `observe` only once per finished hand. To match the duplicate evaluation, defer both observation updates until after the second leg.

To reproduce the fourth evaluation, start with the generated history.npz and earlier tables. Run these commands in a copy to preserve the saved evidence.

```sh
python -m cfr.arena
python -m eval.arena_ladder --dev
python -m eval.arena_ladder
python -m eval.arena_restricted
python -m eval.arena_probe
python -m eval.arena_online

```

Training alternates two frozen-policy response fits with two counterstrategy fits per round. The learner faces a mixture of its latest strategy and the running mean of the responses. Each round atomically replaces arena.npz. Resume with `python -m cfr.arena --resume`. The default release uses history.npz because the adversarial candidate failed its standalone checks.

* [Ladder](arena-ladder.csv) and arena-ladder.npz use opponent order random, call, raise, TAG, equity, tracker, bandit. The six policy rows are v3 blueprint, experimental blueprint, experimental solve, previous full, experimental full, and new ranges with the v3 checkpoint. **range-only** names this last row, the shipping default with the full solver and exploit adjustment. **range-gain** compares it to v3-full. **selfplay-gain** compares the experimental full bot to the shipping default. The last axis stores pair means in bb per hand. For adaptive opponents, average within independent sessions before calculating uncertainty.
* [Restricted responses](arena-restricted.csv) report the opponent's winnings. In arena-restricted.npz the scores array uses policy indices 0, 1, 3, 4 and 5 in that order. style5 stores the three full-bot replays. Response selection uses independent deals.
* [Learned responses and direct duel](arena-probes.csv) compare v3 and experimental v4 blueprints. In arena-probes.npz the scores axes are training target, replicate, tested target, pair. The four arena-br files contain the fitted policies.
* [Online stress test](arena-online.csv) starts with empty statistics and learns against the previous exploit. arena-online.npz stores previous, default and experimental scores by session and pair.
* Historical instructions below reproduce [the third evaluation](REPORT-v3.md) and earlier results. The all-version test suite requires the generated fixtures from each evaluation.

## Third evaluation and history retraining

Use the generated history.npz or retrain it from blueprint.npz with `python -m cfr.history`. Each epoch atomically saves the regrets, raw average weights, regularized policy and epoch number. Resume interrupted training with `python -m cfr.history --resume`. Keep the original checkpoint as the prior. The new index combines public action information with the same private buckets used previously.

```sh
python -m eval.generalise
python -m eval.probes
python -m eval.restricted
python -m eval.duel
python -m eval.dynamics
```

Use a separate copy for reproduction. The evaluation commands replace the corresponding result files. Keep evaluation.pairs equal to generalisation.episodes times generalisation.episode_pairs. Config overrides require fresh JIT caches. All evaluations use fixed work.

* generalisation.csv contains the seven-opponent ladder. generalisation.npz stores seat-averaged bb per hand indexed by opponent (random, call, raise, TAG, equity, tracker, bandit), policy (old blueprint, new blueprint, new solve, old full, new full) and duplicate pair. The routing array counts pairs using the v1 fallback. Reshape adaptive scores into sessions before statistical analysis.
* probes.csv lists learned response scores. Target 0 is the old blueprint and 1 is the retrained one. Each response file records the first index as training target and the second as replicate. probes.npz stores scores indexed by training target, replicate, evaluation target and pair.
* restricted.csv shows held-out winnings from the selected responder’s perspective. Styles 0 and 1 are TAG and equity. The remaining eight are the rows of restricted.styles in config.json plus two. restricted.npz stores evaluation scores, selection means and pilot counts in old blueprint, new blueprint, old full, new full order.
* duel.csv reports the new blueprint against the old blueprint directly. duel.npz holds pair scores. See [the first report](REPORT-v1.md) and [the second report](REPORT-v2.md) for context.

## Reproduce the second evaluation

Run from the repository root after training. Use a separate copy if you want to preserve the original evidence.

```sh
python -m eval.compare --dev
python -m eval.compare
python -m eval.position
```

The first command runs the TAG development sample. The second runs the full five-policy ladder, using four workers and fresh paired seeds. It writes comparison.csv and comparison.npz. The third replays all TAG deals for both full bots and checks their scores before writing position.csv. The fixed-work results use seconds=0. The timed mode draws more posterior samples, so its results can differ.

The score tensor in comparison.npz is indexed by opponent (random, call, raise, TAG, equity), strategy (blueprint, range, deep, full, previous) and pair. Each value is the seat-averaged net bb per hand. The stats array stores the shared pilot data. The range variant uses the revised preflop policy with range-weighted single-reply solving. The deep variant adds a re-raise branch, shared hero response and a next-street approximation. The full variant selects a policy using observed PFR and applies capped adjustments. The previous variant runs the original full policy in bots/legacy.py.

## Rebuild base assets and previous evaluations

Run in a separate copy to preserve the generated checkpoint and evidence. Parameters and seeds live in config.json. Refit and retrain after changing card features, betting abstractions or state bins. Keep fraction and bin arrays sorted. The checkpoint contains no schema compatibility guard.

```sh
python -m eval.match
python -m abstraction.cards
python -m abstraction.matchups
python -m cfr.kuhn
python -m cfr.holdem
python -m cfr.history
python -m eval.ladder
python -m eval.compare
python -m eval.position
```

Training atomically replaces blueprint.npz after each epoch. Use `python -m cfr.holdem --resume` after interruption or increasing epochs. The legacy --probe option uses final regret matching. Use eval.probes for the current paired response experiment. Each epoch averages worker regret tables and adds their linearly weighted strategy sums. Recursive training compiles in each process. The baseline smoke benchmark uses 10,000 pairs. Both ladders use evaluation.pairs and a separate calibration sample. No external service is needed.

## Files

- engine implements immutable transitions, redacted views, dealing and seven-card ranking.
- bots/ranges.py reconstructs public action features and estimates a posterior. bots/deep.py solves the local game. bots/solver.py exposes Bot. The original solver is in bots/legacy.py.
- abstraction/matchups.py generates matchups.npz from cards.npz. Rebuild both when changing equity tables or band counts.
- abstraction fits one-dimensional Wasserstein clusters using coordinate medians of sorted equity samples. The ten centers per street and preflop equity table are in cards.npz.
- cfr contains shared sampling and regret routines, the Kuhn validation and Hold’em trainer.
- eval contains profiling and duplicate matches. The historical run in REPORT-v1.md uses results.csv and scores.npz generated by eval.ladder. The second run uses eval.compare. scores.npz stores scores in bb per hand averaged within pairs, with axes opponent, mode and deal. Opponent order is random, call, raise, TAG, equity. stats contains pilot successes and trials for VPIP, PFR, first postflop aggression and folding to a flop continuation bet.
- tests includes unit, reference, replay and result checks. development.csv records an earlier model on separate deals.


Run `python -m eval.robustness` to reproduce the five extra TAG calibration trials in sensitivity.csv.

