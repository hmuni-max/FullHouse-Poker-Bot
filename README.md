# FullHouse Poker Bot

100 bb per player, button posts 0.5 bb, big blind posts 1 bb, no rake. Python 3.12 with compiled NumPy/Numba kernels. See [REPORT.md](REPORT.md) for measured performance, including a paired comparison against the previous version. The included checkpoint and card tables are ready to use.

## Run from this directory

Use a fresh virtual environment. On Windows replace python with the path to your Python 3.12 executable if needed.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -v
python -m eval.profile
python -m eval.cost
```

The first run includes JIT compilation. After source or config changes, set NUMBA_CACHE_DIR to a **new empty directory** before starting Python. Numba may otherwise reuse code compiled with older imported functions or global constants. On PowerShell use `$env:NUMBA_CACHE_DIR = Join-Path $env:TEMP ([guid]::NewGuid().ToString())`. Keep the supplied files together. The result audit tests use the included score and strategy files.

## Safety & Guardrails

The bot includes several game-theoretic safety features to prevent excessive deviation from the CFR blueprint and to reduce exploitability:

**Opponent model decay** (`config.json` → `model.decay` = 0.995): Opponent observations decay by 0.5% per hand, preventing old hands from permanently poisoning the opponent model.

**Safety floor** (`config.json` → `model.safety_floor` = 0.15): After all exploit adjustments, the final strategy is blended back toward the CFR blueprint: `w = 0.85 × w_adjusted + 0.15 × w_blueprint`. At least 15% of the equilibrium strategy is always preserved. The floor adapts: it decreases when the opponent folds frequently (easy to exploit) and increases when the opponent rarely folds.

**Exploit cap** (`config.json` → `model.exploit_cap` = 0.30): Total variation distance from the blueprint is capped at 30%. If exploit adjustments push the strategy further, the deviation is scaled back proportionally.

**Counter-exploitation detection**: If the bot's showdown win rate drops below 45% over 20+ showdowns, the effective exploit cap is reduced (halved below 35%, reduced by 25% below 45%), forcing the bot to play closer to equilibrium when being counter-exploited.

**Blueprint adaptation**: The bot tracks the opponent's fold rate to bets and shifts toward aggression when the opponent overfolds (>65% fold rate), or away from aggression when the opponent rarely folds (<25% fold rate).

**Selective showdown / muck tracking**: The bot counts how often opponents reach showdown but muck without revealing cards. A high muck rate shifts probability from fold toward raise, counteracting the bias where shown cards only appear when strong.

**Bet-size sensitivity**: When facing bet sizes far outside the abstract bet grid (more than 1.5× or less than 0.5× the largest abstract raise), the bot shifts probability based on actual pot odds rather than abstract raise sizes.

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

Create one instance per opponent. Use `Bot(mode=2, seconds=0)` to reproduce the V17 fixed-work policy with the history checkpoint and learned opponent statistics. The constructor defaults to a one-second soft budget when seconds is omitted. Pass `adversarial=True` to try the experimental self-play checkpoint. Mode 0 uses the selected blueprint alone. Mode 1 uses solving with population priors. Mode 2 also learns from the opponent. All three modes keep the same solver family when the opponent raises frequently. For V16 use `Bot(mode=2, seconds=0, relative_pressure=False)`. For V15b use `Bot(mode=2, seconds=0, learn_opening_context=False)`. For the V15 prototype use `Bot(mode=2, seconds=0, selective_counter=False)`. For V14c use `Bot(mode=2, seconds=0, learn_resilience=False)`. For V14b use `Bot(mode=2, seconds=0, require_openings=False)`. For the V14 prototype use `Bot(mode=2, seconds=0, learn_counter=False)`. For V13 use `Bot(mode=2, seconds=0, learn_probe_response=False)`. For V12 use `Bot(mode=2, seconds=0, learn_cycle=False)`. For V11 use `Bot(mode=2, seconds=0, learn_shift=False)`. For V10 use `Bot(mode=2, seconds=0, learn_catch=False)`. For V9 use `Bot(mode=2, seconds=0, learn_guard=False)`. For v8 use `Bot(mode=2, seconds=0, learn_wide=False)`. For v7 use `Bot(mode=2, seconds=0, learn_folds=False)`. For v6 use `Bot(mode=2, seconds=0, learn_sizing=False)`. For v5 use `Bot(mode=2, seconds=0, continuous=False)`. For v4 use `from bots.v4 import Bot`.

Nonempty histories must reconstruct the supplied state. Missing histories are accepted for compatibility but discard the evidence from prior actions. Pass all public actions so far as the fourth View field. After a completed hand call `observe` once for mode 2, including any publicly revealed showdown as shown below. In an external server reconstruct the public state by replaying actions with step. Use integers throughout.

* Cards are 0–51. Rank is card modulo 13, from deuce to ace. Suit is integer division by 13. The engine deals two cards for seat 0, two for seat 1, then five board cards. Reveal 0, 3, 4 or 5 board cards. Never send hidden cards to act.
* Seat 0 is always the button and acts first preflop. Seat 1 acts first after the flop. Swap player identities between hands.
* State holds cumulative contributions for each seat, actor, street (0 through 3, terminal 4), street action count, last full increment, and fold winner plus one (0 otherwise). One chip is half a big blind. Pot is the sum of contributions. Remaining stacks equal 200 minus each contribution.
* Actions are −1 for fold, 0 for check/call or a positive **total hand commitment** after a bet or raise. Add the player's prior street contributions to a server's street raise-to amount. limits returns cost and minimum new total, with zero minimum when raising is closed. payoff gives net bb for seat 0.
* A zero time budget runs fixed work for repeatability. Positive seconds set a soft sampling deadline on postflop decisions. Warm up the chosen mode before enforcing deadlines. Compilation, a final sampling batch, solving and scheduling can overrun the deadline. Timed sampling varies by machine.

## V17 · Varying opening sizes within a match

[Measured results](REPORT.md) · [Offline comparison](mix-results.html) · [Previous report](REPORT-v16.md)

The default full policy is V17. For deterministic comparisons use `Bot(mode=2, seconds=0)`. Use `relative_pressure=False` to restore V16. The new response requires the V16 learning path. It changes postflop behavior and uses the same blueprint, card abstraction and solver.

### What V17 measures

An opponent can attack small postflop leads, fold relatively rarely to those leads and fold more often to a larger one. V16 discounted such a pattern when the larger-bet fold rate was close to 40% or the opponent varied oversized preflop openings. In V17, `bots.probing.response_gap` estimates additional support from the difference in public responses to the two prices.

* This branch only restores part of the pressure suppressed by the earlier preflop size rule. It keeps the previous support if that value is higher. The V16 response against frequent re-raises by selective openers takes precedence.
* The multiplier is zero with 18 or fewer observations at either price. Sample weight reaches one at 42 per price. Fold-rate separation ramps from 14 to 26 percentage points, larger-bet folds from 29% to 40% and small-bet raises from 14% to 24%. Small-bet folds above 16% gradually reduce support to zero by 26%. Preflop re-raises over twice the matched pot dampen support as their share rises from 10% to 40%.
* These are smooth heuristic weights. The public counters pool board textures and hand ranges. A measured fold gap can therefore have causes other than price. No opponent name or private opponent card enters the decision.

### Mixed opening opponents

`cfr.mixing` starts from eight V16 search winners and fits 50 parameters using the full bot with online updates. The first 46 entries follow V15b. On eligible preflop raises, entry 39 selects the oversize branch. Instead of always using entry 40, the attacker mixes that price with entry 46. Entry 47 is the base probability of the second price. Entry 48 adjusts it for the attacker’s own hand strength. A configured offset shifts it with the current bluff or value phase. Entry 49 adds uniform multiplicative noise. The requested increment is clipped to 2.2–49.5 times the matched pot, rounded to chips and capped at the stack. Older 46-entry attackers retain their original behavior.

The search uses eight rounds of 18 candidates per starting policy. It scores each candidate over 500 duplicate pairs and selects among 17 archived candidates using 4,000 other pairs. The two search rounds use different seeds. The first trains against V16, and the second against frozen V17 with the same starting vectors. Parameters and streams are in `config.json` under `mixing`. Search bounds and baseline optimization settings are inherited from `opening`, `resilience.balance.search`, `commitment.search` and `live.search`.

### Reproduce V17

Use the dependencies and cache instructions above. The following commands overwrite matching results. The first public replay warms up the compiled kernel. Training and the full experiments are CPU-intensive.

```sh
python -m unittest tests.test_ambush.Attack.test_large_replay
python -m cfr.mixing
python -m eval.mixing dev check confirm
python -m cfr.mixing --retrain
python -m eval.mixing attacks direct ladder prior replication sizes sweep controls history holdout
python -m eval.mix_behavior
python -m eval.mixing_report
python -m unittest discover -v
```

* `mix-agents.npz` and `mix-response.npz` contain winners, archives, training traces and validation returns for the two searches. The search maximizes attacker profit. Evaluation reports show the bot’s net profit.
* `mix-dev` and `mix-check` are development streams. `mix-confirm` includes wide-v16-1 and six previous safeguards. `mix-attacks` and `mix-direct` test the new V16 and V17 attackers. `mix-replication` repeats wide-v16-1 and all eight V16 attackers on another stream. The [behavior audit](mix-behavior.csv) checks the first 20 sessions of these attackers’ primary matches, with the original target on the confirmation stream. The audit measures standard deviation in half-blind chips within each session. Support values are end-of-session summaries.
* `mix-ladder` includes the ten reference bots, `mix-prior` the 16 earlier opening attackers and `mix-history` the other 87 earlier adversaries. `mix-sizes`, `mix-sweep` and `mix-controls` vary preflop opening size, stack commitment and the relationship between sizing and hand strength.
* Panel CSVs show rates in net bb/100. The NPZ array `scores[opponent, policy, pair]` stores average net bb per hand in each duplicate pair. The policy axis begins with V16 and V17. The `mix-holdout` stream rechecks wide-v16-2 on 200,000 new pairs after its initial negative shift. The ladder adds the blueprint and population solver. The gain row compares the live bots on matched sessions. `mix-summary.csv` treats opponents within a panel equally and separates the original opponent from the eight repeated attackers.

## V16 · Playing against oversized openings

[Evaluation](REPORT-v16.md) · [Interactive comparison](opening-results.html) · [Previous report](REPORT-v15.md)

V16 uses the same history blueprint, opponent model and solver as V15b. The change concerns **postflop decisions**. A 10× preflop open means adding 10 times the matched pot of 2 bb above the 1 bb big blind, for a raise to 21 bb. This risks 40 of the remaining 198 half-blind chips. Previously an opponent could make a few such opens to discourage larger postflop leads, even while attacking small leads.

### How decisions change

V15b gradually disables its extra response as the average fraction committed by oversized preflop opening bets rises from 11% to 19%. V16 keeps that rule and restores a fraction of the suppressed weight based on public behavior. For old weight `w` and evidence `e` the new weight is `w + (1 - w) * e`. Preflop calling and raising rules are unchanged. Evidence does not require seeing folded cards.

* The rule uses the existing counters for how often opponents raise small postflop bets and fold to smaller and larger bets. Only early responses to bets in small pots with a legal raise count. The fold gap is the fold rate against larger bets minus the rate against small bets.
* Evidence combines four smooth multipliers. The sample multiplier starts after 10 observations in **each** size class and saturates at 32. The larger-bet fold rate ramps from 40% to 56%, the fold gap from 15 to 32 percentage points and the small-bet raise rate from 11% to 21%. The product gives the weight before adjusting for oversized re-raises. A single missing signal makes the added weight zero.
* When the share of preflop re-raises larger than twice the matched pot rises from 10% to 40%, progressively require more observations and a wider fold gap. The same caution applies when the standard deviation of the first oversized opening amount rises from 0.5 to 2 chips. The bot uses the stronger of the two signals. At full caution, an extra sample multiplier rises from zero to one over 32–64 responses at each price. A second multiplier rises over a 30–45 percentage point gap. Strong evidence can still restore the original response.
* Existing preflop and postflop safeguards still apply. In particular, selective opponents who frequently re-raise can still trigger the earlier defensive policy. These are heuristic weights. The size classes are observational, so the hands and boards reaching the two sizes can differ.

### Reproduce the V16 experiments

Use a fresh Numba cache when upgrading. The supplied checkpoints are ready for inference. The commands overwrite their corresponding saved evaluations and models. Full simulations are CPU-intensive. Run from the project root.

```sh
python -m unittest tests.test_opening.Context tests.test_ambush.Attack.test_large_replay
python -m cfr.opening
python -m eval.opening dev check
python -m cfr.opening --retrain
python -m eval.opening confirm review reserve attacks direct repeat sizes ladder sweep controls regression
python -m eval.opening_diagnostics
python -m eval.opening_report
python -m unittest discover -v
```

* `config.json` under `opening` defines the initial policies, deal streams, evidence thresholds and worker count. Both searches use the same eight starting vectors. The cross-entropy search retains the 46-parameter opponent and settings from V15b. It now varies entry 39 from 1% to 50% and entry 40 from 2.2× to 49.5× pot. Entry 39 is the conditional probability of choosing the oversized option given an eligible opening raise. Each candidate uses one requested overbet size throughout a match. Rounding and the stack cap determine actual chip amounts.
* `opening-agents.npz` contains the search against V15b, and `opening-response.npz` the search against frozen V16. Each file includes the target mode, candidate profits, validation profits, archived vectors and winners. The solver updates its model during every rollout. Each candidate and validation trial starts with a fresh model.
* `opening-dev` and `opening-check` cover development. `opening-confirm` tests the original attack and four past matchups on another stream. `opening-attacks` and `opening-direct` test the two sets of winners. The `opening-repeat` run uses 200,000 new pairs for the three inconclusive direct matchups. `opening-sizes` changes only the opening multiplier of the original 10× attacker. `opening-regression` covers all 87 previous adversaries. `opening-ladder` includes the two live bots, blueprint and population solver. `opening-sweep` and `opening-controls` check stack fractions and the link between sizing and hand strength.
* The [behavior audit](opening-behavior.csv) shows public frequencies over 50 sessions per opponent and the mean evidence weight at the end of a session. The weight measures support for the response and does not count changed decisions.
* Each panel has a CSV of net bb/100 and an NPZ with `scores[opponent, policy, duplicate pair]` in net bb per hand. Columns start with V15b and V16. Both seat assignments share model state until both hands finish. Models reset every 500 pairs. Confidence intervals use those independent sessions. Compare versions with the paired gain row. The `opening-review` panel repeats the five confirmation opponents on fresh cards after refining the response to oversized preflop re-raises. The `opening-reserve` panel covers the original 10× attack, variable-2 and v9-response-4 on deals reserved for the final policy. The archival `opening-initial-*` and `opening-intermediate-*` files use the same V16 label for earlier candidates. To reproduce either candidate, work in a separate copy with a fresh cache and set `opening.evidence.opening_sd_chips` to `[200, 201]`. For the initial version, set `reraise_share` to `[1.0, 2.0]`. For the intermediate version, keep the current share thresholds and set `reraise_sample` to `[24, 48]` and `reraise_gap` to `[0.25, 0.40]`. The original time-budgeted interface remains available, but only the fixed-work solver is benchmarked here.

## V15b · Recognizing pressure and traps

[Evaluation report](REPORT-v15.md) · [Interactive comparison](resilience-final-results.html) · [V14c results](REPORT-v14.md)

Use `Bot(mode=2, seconds=0, learn_opening_context=False)` for the V15b fixed-work solver. Its blueprint and action abstraction are unchanged. The live constructor still allows a soft time budget. For consistent comparisons, the evaluation uses the fixed-work path including all online model updates. The public API and hand encoding are unchanged. Use one bot per opponent. Pass actions from completed hands to `observe`, and omit hidden showdown cards. Never pass a replay’s face-down cards to the acting player.

### Decisions and memory

* The earlier response to small bets could become too aggressive against a player who opens selectively yet frequently re-raises. V15 returns to the prior cycle strategy for postflop decisions when both preflop situations have at least 12 observations, opening frequency is below 45% and the raise frequency when facing a bet is above 13.5%. It keeps learning and re-evaluates the condition every hand. The switch uses observed actions alone.
* The V15 prototype counts preflop openings greater than twice the matched pot separately from re-raises. It can use pooled small-bet response frequencies to handle opponents that jitter their sizes. V15b discounts this branch gradually with the mean fraction of stack risked on those opening overbets. It applies full weight through 11% and fades out by 19%. It also requires evidence of postflop overbets. If the opponent caps ordinary opening sizes, repeated large re-raises can supply additional evidence.
* Where this evidence overrides the older safeguards, V15b scales counter-raises by the local estimate of weak hands. That estimate uses public showdowns and folds to raises, with shrinkage toward the wider history. Facing a trap, the bot can preserve chips by reducing speculative raises. The model is heuristic. Its mixture weights and thresholds have no guarantee of equilibrium safety.
* `selective_counter=False` reproduces the V15 prototype. `learn_resilience=False` reproduces V14c. Turning off a parent feature also disables the dependent improvements. The new response logic is shared by the fixed-work and timed solver paths.

### Reproduce V15b

The archive already includes every score file and selected strategy. The commands below regenerate those files and overwrite previous runs in the same directory. Run them in order with the pinned dependencies. Use a fresh cache after changing source or configuration. A single-process warmup such as `python -m unittest tests.test_ambush.Attack.test_public_replay` avoids compiling the same kernels concurrently.

```sh
python -m cfr.live_response --v14c
python -m eval.resilience_diag
python -m eval.resilience_check dev check
python -m cfr.live_response --v15
python -m eval.resilience
python -m eval.resilience_check confirm unseen replication stress
python -m cfr.live_response --v15b
python -m eval.balance
python -m eval.balance --direct
python -m eval.balance --combine
python -m eval.risk_check
python -m eval.risk_check --large
python -m eval.resilience_report
python -m unittest discover -v
```

### Training and score files

All new parameters and seed blocks are in `config.json` under `resilience`. The attacks extend the V14c family described below. Entries 0–37 keep the same meaning. Entry 38 controls how often to cap a large postflop opening. Entries 39 and 40 control the frequency and size of oversized preflop opens. Entries 41–43 set trap frequency, value threshold and bluff rate against larger leads. Entry 44 jitters the response to small bets. Entry 45 sets the postflop cap. A requested ratio is a multiple of the matched pot and is rounded to the chip grid. The attack policies see public action history and their own cards. They cannot read the opponent’s hand or detector state.

* `resilience-agents.npz`, `resilience-response.npz` and `resilience-balance.npz` contain attacks trained against V14c, V15 and V15b in that order. All runs start from the same six parameter vectors and use separate training, validation and evaluation streams. Scores in the search archives are attacker profit. Match reports always give bot profit.
* `resilience-focus.csv` compares previous defenses against counter-response-4. `resilience-behavior.csv` records response frequencies and the fraction of sessions ending with each V14c safeguard active. `resilience-diagnostic.csv` compares V14c against paired controls that disable selected attacker tactics. The no-bypass column disables the opening cap and oversized preflop opens. The trap and jitter control turns off both together. `resilience-dev.csv` and `resilience-check.csv` compare V14c with the first revision during development.
* In the final archives, `scores[opponent, policy, pair]` gives the mean net bb of both seats. The first two policies are V14c and V15b. Their paired difference is the final CSV row for each opponent. V15, V13 and the blueprint and solver references appear only on the applicable panels. `eval.balance --combine` inserts the newly simulated V15b scores into the previously saved comparison for the identical deals. The `resilience-replay-*.npz` files are those additional scores.
* `resilience-final-attacks.csv` includes all 75 primary adversaries. `resilience-final-ladder.csv` covers ten reference bots. `resilience-final-confirm.csv` has an independent comparison with V13. `resilience-final-replication.csv` repeats the V14c challengers and the target opponent. `resilience-final-unseen.csv` contains the V15 challengers that informed V15b. `resilience-final-direct.csv` contains searches trained against V15b. Their maximum possible opening bet is below the revised risk threshold. `resilience-final-review.csv` rechecks counter-response-4 and variable-2 with unused deals after narrowing the fade interval. `resilience-final-large.csv` extends the opening sizes beyond the search bounds. The stack sweep, control and stress files cover the shorter sensitivity checks.

## V14c · Defending small bets

[Results and limits](REPORT-v14.md) · [Final comparison](ambush-final-results.html) · [Prototype comparison](ambush-results.html) · [Previous report](REPORT-v13.md)

Use `Bot(mode=2, seconds=0, learn_resilience=False)` to reproduce V14c. Use `require_openings=False` to reproduce V14b. Use `learn_counter=False` for the first prototype labelled `v14` in the CSV files and `Bot(mode=2, seconds=0, learn_probe_response=False)` for V13. The new logic requires the full V13 learning path. The training target includes the history blueprint, fixed-work solver, and opponent updates. The checkpoint is unchanged. All evaluations here use fixed work, so a wall-clock budget may give different results.

### What V14c learns

* On the flop, turn and river, record the opponent’s first response to an opening bet in pots of at most 24 bb before betting. Keep separate counts for bets up to 51% of the pot and larger bets. A raise size is the additional raise divided by the pot after matching the lead. Ignore all-ins and common half-pot and pot raises as evidence of a distinctive size. Common non-all-in raises still count in the denominator.
* For each ratio bin, accumulate a count, the sum of prior high contributions and the sum of their squares. The detector needs the same ratio to recur across different pot sizes. The confidence weight increases with frequency and concentration and falls if the opponent reacts similarly to larger bets. These statistics use only public action history. The learned ratios come from completed hands. No attacker ID, hidden hand strength, switch timer or seed enters the decision.
* With strong evidence, move some small bets, checks and shoves toward two-thirds pot. Facing a postflop re-raise with chips left to raise, mix in a conservative response using sampled equity against a random hand. At maximum confidence the mix is 92%, calling from 77% equity and shoving from 94%. These are the prototype rules. The thresholds can be exploited and do not provide a game-theoretic safety guarantee.
* The revised V14b policy backs off the whole probe adjustment when more than 1.5% of the opponent’s preflop raises exceed twice the matched pot. Otherwise, when re-raised for more than 90% of the pot with a commitment below the existing upper cutoff, V14b can choose the smallest abstract re-raise with sampled equity between 22% and 88%. This counter is reduced as medium-sized opening overbets become common. At high opening rates the policy also restores more of the prior solver response where similar bets have proven weak. The activation rate depends on public actions. This is a heuristic and the raise size can be substantial after a large bet.
* The default V14c additionally requires at least three postflop opening raises above twice the matched pot before activating the detector. These must be openings, including bets after a check. A recurring re-raise size alone is insufficient. This rule preserves the prior strategy against value bettors who use one size regardless of our lead. The trigger does not use the opponent’s identity.
* Keep one instance per opponent. Omit both `opponent_hole` and `board` from `observe` when the hand is mucked. Only use public reveals. In duplicate evaluation each pair starts with the same opponent state and both updates are committed after the two hands. The policy is reset each 500 pairs for independent sessions.

### Reproduce V14c

Run in order from the project root to regenerate the evidence. Commands overwrite the matching local results. The archive already includes the output files. Keep a separate copy if comparing regenerations.

```sh
python -m cfr.live_response --anti-probe
python -m eval.ambush_probe
python -m eval.ambush_trace
python -m eval.ambush_dev
python -m eval.ambush_dev --check
python -m cfr.live_response --v14
python -m eval.ambush_main
python -m eval.ambush_more
python -m eval.ambush_followup
python -m eval.ambush_summary
python -m eval.ambush_report
python -m eval.counter14 check
python -m cfr.live_response --counter
python -m eval.counter14 unseen confirmation
python -m eval.counter_ladder
python -m eval.counter_ladder --combine
python -m eval.final14
python -m eval.final14 --combine
python -m eval.final_repeat
python -m eval.counter_report
python -m unittest discover -v
```

The `ambush` section of `config.json` contains separate seed ranges, search bounds, initial candidates, sample sizes and response coefficients. The live search shares the existing episode length, update rate and variance floor. With a fresh Numba cache, run a single-worker warmup before launching multiple searches, for example `python -m unittest tests.test_ambush.Attack.test_public_replay`.

* `ambush-agents.npz` and `ambush-response.npz` store the V13 and V14 searches respectively. Each uses six starting points based on the prior cycling opponents. Indices 0–27 follow the V13 family. Index 28 gives the relative range of independent duration jitter and 29 salts a deterministic schedule per session. Indices 30–33 are the value thresholds and weak-hand raise probabilities in each regime, ordered value regime first. Index 34 sets the raise as a multiple of the matched pot. Index 35 controls legal losing mucks, 36 the minimum river calling strength with a raise available, and 37 a direct call threshold for small bets. A target size of zero disables the special response. Attackers learn from realized profit through population search. The attack code never reads the bot’s private hand or any detector state.
* In `ambush-diagnostic`, compare the V13 probe ablation, standard V13 and three attacker controls. `ambush-trace.csv` counts bets and visibility events from exact replay. `ambush-dev` compares V13, V14 and the small-to-medium sizing change alone. `ambush-check` evaluates the candidate on separate deals. All final panels use other deals.
* Each NPZ score array is indexed by opponent, policy and duplicate pair. Policies run in CSV order, excluding the final paired gain row. Scores average both seats in bb. `ambush-attacks` uses a common deal stream across opponents. `ambush-ladder` uses separate streams across opponents and matches cards across policies. `ambush-models` contains legacy sizing diagnostics for V13. `ambush-sweep` and `ambush-controls` test stack sizing and information in bet sizes.
* `ambush-replication` repeats both groups trained against V13. `ambush-unseen` evaluates all V14 search winners on new deals. `ambush-followup` repeats the highest validation winner on another stream. `ambush-stress` varies timing and sizing. `ambush-shown` and `ambush-untargeted` use the primary deals and change one attacker rule. `ambush-effects.csv` gives paired changes for these controls. `ambush-summary.csv` reports matched session averages, including the split by actual phase in each session.

### Reading the revised results

* `ambush-counter.npz` contains six new searches targeting V14b with the same candidate family, starting points and independent training and selection seeds. These opponents were held out from V14b development. Use `ambush-final-unseen.csv` to assess them against the final revision. No additional searches trained against V14c. The previous V14 attackers informed the new policy and are no longer an unseen test. `ambush-counter-confirmation.csv` retests all twelve V13 and prototype attackers on separate deals.
* `ambush-counter-check.csv` compares V13, V14b and the prototype during development. `ambush-replay-*.npz` contains the new V14b rollouts for every ladder opponent, attacker, stack sweep and sizing control. The combine step takes the already recorded scores from the other policies on those same hands and inserts V14b as the second policy. No simulation is counted twice. These intermediate tables use the `ambush-counter-` prefix. `gain` is V14b minus V13 in these tables.
* The `eval.final14` commands play V14c and combine scores using the same matched panels as V14b, plus a separate ladder on new cards for V13 and V14c. `ambush-guarded-*.npz` stores these simulations. `ambush-final-*.csv` and matching score archives put V13 first and V14c second. The gain is V14c minus V13. The remaining columns, where available, are V14b, the first prototype, blueprint and solve in that order.
* `ambush-final-summary.csv` includes group averages. Its replication row is the V13-trained half of the fresh confirmation panel and its prototype row is the other half. The all-shown, targeting-off and timing stress controls in the prototype dashboard concern the first policy. The final comparison has its own chart and report. The separate `ambush-final-repeat.csv` covers four post-hoc regression checks on a new seed range. The V9 matchups had the largest absolute V14b shifts among their family. The fourth was the largest decrease against a V14b search winner.

## V13 · Repeated bluff and value switches

[View the offline results](cycle-results.html) · [Read the report](REPORT.md) · [Inspect the ladder](cycle-ladder.csv)

Instantiate `Bot(mode=2, seconds=0, learn_probe_response=False)` for the evaluated fixed-work path. Each opponent needs its own instance. The server supplies only the acting player’s cards and visible board to `act`. Commit completed public histories using `observe`. Pass the opponent’s cards only after a genuinely revealed showdown. Setting `learn_cycle=False` restores V12. Disabling `learn_shift` also disables the new model.

### What changes during play

* The baseline solver, hand abstraction, preflop logic and V12 change detector remain in place. `bots/cycle.py` adds evidence about medium overbets. It compares how often the opponent opens and raises near the current commitment fraction. The smoothed tail grid uses a half-bandwidth offset to align it with the actual size. A recent decline in raises reduces extra bluff catches. Opening bets need stronger support.
* Each completed hand contributes at most one labeled overbet. The model records its street and fraction of the remaining stack. If the hand reaches a public showdown it estimates the opponent’s equity using only the board visible at the time of the bet. A same-street fold to counterpressure receives 0.65 of a weak-hand observation. An uncalled bet gives no hand-strength label. A fold is an imperfect proxy. Reveal selection can bias the estimate.
* Nearby sizes share information through linear interpolation and a local weighted average. Sparse evidence is pulled toward the broader history. Repeated weak hands at a size can support a small raise instead of passively allowing a frequent bluffer to win. In small pots with frequent overbet raises, V13 can probe cheaply with part of the probability otherwise used for shoving or checking. V12 remains available for matched replay.
* The model has no access to attack parameters, opponent name, elapsed session fraction or hidden cards. Updates accumulate in hand order but stay invisible to both duplicate legs until the pair ends. The test harness resets profiles every 500 pairs. Longer matches, a positive time budget or missing histories can produce different behavior.

### Reproduce V13

Use a fresh Numba cache as described above. Keep the supplied checkpoints and earlier opponent files in place. Training and evaluation overwrite the corresponding outputs. The release already includes the resulting data.

```sh
python -m cfr.live_response --v12
python -m eval.cycle_probe
python -m eval.cycle_dev
python -m eval.cycle_dev --check
python -m cfr.live_response --v13
python -m eval.cycle
python -m eval.cycle_more unseen
python -m eval.cycle_more replication
python -m eval.cycle_more control
python -m eval.cycle_more stress
python -m eval.cycle_followup
python -m eval.cycle_summary
python -m eval.cycle_report
python -m unittest discover -v
```

The `cycle` section of config.json contains model thresholds, training and test seeds, and stress settings. The search inherits the learning rate, variance floor, hand sampling and session length from `live.search` and the starting spread from `commitment.search`. The experiment uses common cards within a matchup and independent seed blocks for each evaluation panel, except for the deliberately matched control. Work is partitioned on whole-session boundaries.

### How to read the results

* `cycle-agents.npz` stores six winners trained on V12. `cycle-response.npz` stores six additional opponents trained directly on frozen V13. Both include candidate archives, round scores and validation profits from the attacker’s perspective. In the 28-parameter family, parameters 0–24 follow V12’s attack family below. Parameter 15 now gives the first cycle’s bluff-phase fraction. Parameters 25–27 set cycle length in duplicate pairs, the residual probability of a bluff raise with a qualifying weak hand in value mode, and the bluff-phase fraction in subsequent cycles. The attacker can respond to public fold rates. Each phase can include ordinary bets.
* All evaluation rates use bot net bb/100. In the NPZ files, `scores[opponent, policy, pair]` averages the two seat-swapped hand returns. CSV rows list the policies in order with a final gain row for the second policy minus the first. The diagnostic compares V10, V12 and V11. Development compares V12, V13 and V13 with small probes disabled. Final ladder rows also include the blueprint and population solver.
* `cycle-attacks.csv` combines the V12 search winners and the 39 earlier opponents. `cycle-replication.csv` repeats the latest 18 primary challenges on separate deals. `cycle-unseen.csv` evaluates the six V13 search winners on fresh deals. The separate `cycle-followup.csv` repeats the strongest V13 validation attacker over 200,000 additional pairs. These opponents are unseen during defense development but belong to a related strategy family.
* `cycle-phases.csv` separates bluff and value periods. `cycle-summary.csv` includes paired group means, the single-switch control and recovery windows. The history effect subtracts returns against the same opponent with early targeted bluffs suppressed. The late behavior rule stays fixed. A negative effect indicates that those early bluffs still cost the bot money.
* `cycle-stress.csv` varies the period and residual bluff probability of the strongest V12 validation attacker. The `sweep` and `controls` panels test stack commitments and sizing information. `cycle-models.csv` stores the reference V12 sizing diagnostics.

## V12 · Adapting when a bluffer switches to value

Open [the offline comparison](shift-results.html) for all 39 attacks, the full ladder, results after the switch, replication and controls. The [V12 report](REPORT-v12.md) explains how much of the history effect remains. To reproduce V12, disable `learn_cycle` in mode 2. To compare V11, set `learn_shift=False`. Both versions use the same blueprint, search and solver budget. Keep separate bot instances for separate opponents.

### How it works

* V11 uses cumulative evidence to call more frequently against a particular class of postflop overbets. An opponent can bluff early, stop bluffing, then collect extra calls. V12 checks whether the opponent still responds to a bet with the same kind of raise. Opening bets are excluded from this check because they can stay frequent after the bluffs stop.
* `bots/shift.py` activates after five weighted raises at a cumulative rate of at least 17%. A one-sided cumulative sum compares a 7% rate with a 24.5% reference. The score increases on missed raises and decreases when raises resume. It stays between 0 and 16. The estimated rates are heuristic reference points. They are not calibrated probabilities of a bluff.
* `bots/guard.py` smoothly reduces V11’s extra bluff catches from full weight to zero as the score rises from 2.95 to 4.60. After 50 opportunities the thresholds rise by up to 4.25 to reduce false alarms in long matches. The original overbet defense stays active. No opponent identity, switch time or hidden cards enter this rule. New evidence can restore the extra calls. This adjustment inherits V11’s limits on the affected bet sizes and its lack of a formal safety guarantee.
* `Bot.observe` consumes a completed public hand. In the duplicate harness, both legs decide from one prior profile. Updates accumulate in hand order and become visible only after both legs. Each 500-pair evaluation session starts from empty profiles. A deployment with longer histories, different update timing or a wall-clock budget can play differently.

### Reproducing V12

Use a fresh Numba cache as described above. These optional commands overwrite the corresponding supplied results. Run from the project directory in this order.

```sh
python -m cfr.live_response --v11
python -m eval.shift_probe
python -m eval.shift_dev
python -m eval.shift_verify
python -m eval.shift_trace
python -m eval.shift
python -m eval.shift_history
python -m eval.shift_check
python -m eval.shift_stress
python -m eval.shift_followup
python -m eval.shift_summary
python -m eval.shift_recovery
python -m eval.shift_report
python -m unittest discover -v
```

The `shift` section in config.json sets the seeds, model, search and switch-time sweep. The search uses the learning rate, spread floor and session length in `live.search` and the initial spread in `commitment.search`. The first 22 parameters follow V11’s adversary below. Parameter 15 sets the fraction of a session before the switch. Parameters 22 and 23 set the new flop and later-street value thresholds. Parameter 24 sets the new commitment fraction. Targeted overbet bluffs stop at the switch. Ordinary bets and public fold feedback during the early phase remain part of the simulation.

* `shift-agents.npz` records all six winners, archived candidates, training traces and validation profits from the adversaries’ perspective. The initial policy is eligible for selection.
* Evaluation CSVs use bot net bb/100. The accompanying NPZ arrays index scores by opponent, policy and duplicate pair. Each score averages the two seat-swapped net results in bb. The gain row uses paired unrounded scores. `shift-models.csv` describes the V11 reference’s sizing estimates.
* `shift-diagnostic.csv` compares V10, V11 and V11 against a control that suppresses the early overbet bluffs. Its gain row compares V11 with V10. `shift-diagnosis.csv` splits the comparison by phase. `shift-decisions.csv` audits the central overbet band on development deals, with 19–40% of the remaining stack, at least 1.5 times the pot and a legal raise available. The reduced and fully suppressed columns count decisions by detector state, including cases where the action would have stayed the same.
* `shift-followup.csv` measures the small regression seen in replication against `v10-response-1` over 500,000 more pairs. This matchup was chosen after the replication, before playing the extra deals.
* [The recovery plot](shift-recovery.svg) and `shift-recovery.csv` group results by pairs elapsed after the switch. Only the first 275 pairs are common to all six attacks.
* `shift-summary.csv` weights each attacker equally. The group estimates first average the opponents sharing each session’s deals, then use variation across sessions for confidence intervals.
* `shift-control.csv` repeats the no-early-bluff control on the primary attack deals for V11 and V12. `shift-history.csv` splits the results at each trained switch. For each version the history effect is actual return minus control return. Effect change is V12’s history effect minus V11’s. The late phase is the clean comparison because the attacker’s betting rule is then identical in both arms.

## V11 · Bluff catching against adaptive overbets

Open [the interactive results](catch-results.html) in a browser to compare all seven final evaluation panels offline. See [the V11 report](REPORT-v11.md) for the diagnosis and limitations.

V10 learned to fold frequently to postflop overbets that left most of the stack behind. V11 can reopen some of those folds after observing repeated overbets and raises. The same code runs in the timed and fixed-work adapters. To replay V11 use `Bot(mode=2, seconds=0, learn_shift=False)`. To replay V10, pass `learn_catch=False`. Pass the full public history and call `observe` after each hand. Keep the bot instance for the duration of the match.

### How it decides

* The counters in `bots/commitment.py` weight bets by both the fraction of stack and the pot ratio. `bots/guard.py` uses these counts across postflop decisions and separately when the opponent faces a bet. Lower Wilson bounds on those weighted frequencies provide a conservative heuristic. A low count in either category restricts the adjustment. It also backs off against frequent preflop overbets.
* If V10’s overbet rule would assign extra weight to folding, V11 can redirect up to 98% of that extra weight. It leaves the rest of the policy intact. The original guard operates on bets above pot size committing 12–51% of the remaining stack. Other sizes and V10’s strong-hand responses stay unchanged.
* Of the redirected probability, 35% goes back to the pre-guard solver policy. The other 65% uses a smooth call decision based on the actual pot odds and V10’s 96-sample estimate of equity against a random hand. The required equity increases earlier in the hand and against opening bets. Stronger hands can also shove when the opponent has repeatedly folded to postflop shoves. This signal pools all postflop shoves and can be misleading against an opponent who varies by situation.
* The decision uses no opponent identifier or private opponent state. These heuristics do not provide a game-theoretic safety guarantee. The model’s choices can exceed the original 18% adjustment limit.

### Reproducing V11

Use a copy with the supplied dependencies, checkpoints and a new Numba cache. The archive includes all winners and raw evaluation scores, so the training and evaluation commands are optional. Each command rewrites its corresponding data files.

```sh
python -m cfr.live_response --v10
python -m eval.catch_probe
python -m eval.catch_dev
python -m eval.catch_verify
python -m eval.catch_trace
python -m eval.catch
python -m eval.catch_ablation
python -m eval.catch_check
python -m eval.catch_stress
python -m eval.catch_report
python -m unittest discover -v
```

The top-level `catch` section in config.json controls the search, solver adjustment, holdout seeds and stress test. Search learning rates and episode size come from `live.search`. Initial spread comes from `commitment.search`. Each session uses 500 duplicate pairs. Both participants update only after the second leg. The adaptive opponent uses its cards, public play and elapsed session fraction. The observer counts only events it can see.

The 22 parameters in `eval.live.hunter` control preflop thresholds and sizes (0–5), postflop continuation and ordinary value betting (6–7), street-specific overbet thresholds (8–9), value and bluff sizes (10–11), bluff frequencies by situation (12–14), early play and maximum bluff strength (15–17), feedback from public folds and size variation (18–19), and defense against large bets and shoves (20–21).

`catch-agents.npz` stores the six selected policies, all archived candidates, validation profits and generation scores. Training profits are from the attacker’s perspective. All result CSVs use the bot’s perspective. In the corresponding NPZ, `scores[opponent, policy, pair]` is the mean net bb per hand across both legs. Policy order follows the CSV, excluding the computed gain row. Differences use paired session means before rounding.

* [Diagnostic](catch-diagnostic.csv), [pilot](catch-dev.csv), [second development run](catch-check.csv) and [action replay](catch-decisions.csv) cover development.
* [Full ladder](catch-ladder.csv) compares V10, V11, blueprint and solve. [Adversaries](catch-attacks.csv), [replication](catch-replication.csv), [fixed sizes](catch-sweep.csv) and [sizing controls](catch-controls.csv) compare V10 and V11. [Sizing diagnostics](catch-models.csv) are V10’s end-of-session estimates.
* [V9 comparison](catch-ablation.csv) uses the exact V10 scores from the six new attacks to isolate the previous guard’s effect. Run this after `eval.catch`. [Bluff sensitivity](catch-stress.csv) scales the highest validation scorer’s bluff rates and fold feedback while holding its remaining parameters fixed.

## V10 · Postflop overbet defense

V10 keeps V9’s response to frequent small opens and calls. The additional rule in `bots/guard.py` reacts to a different behavior. An opponent can bet several times the pot with a strong hand while leaving most of their stack behind. The previous defense gave those bets little weight.

* `bots/commitment.py` tracks the amount raised over the current high commitment as a fraction of chips still available after calling. The pot ratio uses the pot after calling. At the next decision the same ratios are `cost / (STACK - paid)` and `cost / (2 * paid)` for the facing player.
* The rule starts above a pot-sized bet, reaches full weight at 1.5 pots and covers 12–51% of the remaining stack with smooth edges. Full sizing weight applies over 19–40%. It requires more than three weighted observations. Support increases if these sizes account for most observed overbets, then decreases for excessive use or frequent preflop overbets. The new counters require only public actions.
* The adjustment uses 96 equity samples against a random hand. At full strength it puts 97% weight on folding below 87% equity, calling up to 97%, and shoving at 97% or higher. These are heuristic cutoffs. The guard leaves preflop, free checks, all-ins and larger commitments alone. Mode 2 uses the same rule under fixed work and timed solving. Set `learn_guard=False` to disable it. The results below use fixed work only.

### Reproduce V10

Run from this directory with the supplied checkpoints and a fresh Numba cache. The search is optional when using the shipped winners. The diagnostic and development commands reproduce pre-evaluation checks. Each command replaces the corresponding local result files, so use a copy to preserve the original run.

```sh
python -m cfr.live_response --v9
python -m eval.guard_probe
python -m eval.guard_dev
python -m eval.guard_trace
python -m eval.guard
python -m eval.guard_ablation
python -m eval.guard_check
python -m unittest discover -v
```

The `guard` section of config.json defines disjoint seed ranges, the new model and the V9 search. The search inherits bounds and learning rates from `live.search` and `commitment.search`. Three starts use 23 parameters. Five more use 32 parameters, adding early opening and calling, later bluff raises at different prices, postflop raises and changes in strength thresholds. The full V9 opponent model updates after each duplicate pair. The opponent sees its own cards, public actions and session progress. It has no access to the bot’s private cards, future board or internal counters.

The checkpoint `guard-agents.npz` stores training profits in `trace`, candidate parameters in `archive`, validation scores in `validation` and winners in `agents`. Use `eval.guard_probe.winners(seed)` to remove padding using `lengths`. Search scores are adversary bb/100. All evaluation rows give the bot’s net bb/100.

* [Initial diagnostic](guard-diagnostic.csv) compares V8 and V9. [Development](guard-dev.csv) compares V9 and V10. The [decision replay](guard-decisions.csv) checks individual development scores for the two profitable validation attacks. The support arrays contain V9’s final confidence in wide play per session.
* [Full ladder](guard-ladder.csv) compares V9, V10, blueprint and solve. [All attacks](guard-attacks.csv), [replication](guard-replication.csv), [fixed sizes](guard-sweep.csv) and [sizing controls](guard-controls.csv) compare V9 and V10. [Sizing diagnostics](guard-models.csv) summarize V9’s showdown model.
* [V8 comparison](guard-ablation.csv) uses the same eight opponents and deals as the first eight rows of the attack panel. It isolates V9’s wide adjustment. Run this command after `eval.guard`, which supplies the V9 scores.
* Each matching NPZ stores `scores[opponent, policy, pair]` in bb per hand. CSV order gives opponent and policy order. The gain is the second policy minus the first, paired before rounding. Confidence intervals use independent 500-pair sessions. See [the V10 report](REPORT-v10.md) for test results and limits.

The remaining sections document earlier versions.

## V9 · Value betting against frequent opens and calls

V9 uses the same `act` and `observe` interface as V8. Give each opponent their own bot instance and provide completed public actions after every hand. Use the showdown keywords described below when cards are publicly revealed. V9’s additional evidence comes from public actions. Set `learn_wide=False` to replay V8.

`bots/wide.py` estimates two frequencies. It counts ordinary preflop raises on opening opportunities and how often an opponent continues against small preflop bets. Lower Wilson bounds and sample counts determine how strongly to use the adjustment. With support for both tendencies, V9 favors pot-sized preflop raises with stronger hands. It can make a small postflop bet with weaker hands if the opponent has been folding. The adjustment only applies early in a betting round, up to 4 bb committed preflop or 14 bb postflop. Postflop it requires a free check. When support is high it can give the selected action up to 94% weight in a blend with V8’s policy. The older 18% adjustment limit applies only to an earlier step.

### Reproduce the evaluation

Use a copy of the archive and a fresh Numba cache. The `wide` section of config.json controls the new response and evaluation seeds. The `live.search` and `commitment.search` settings define the adversary search space. The pilot is optional. Skip the training command to use the saved adversaries.

```sh
python -m eval.wide_dev
python -m cfr.live_response --v8
python -m eval.wide
python -m eval.wide_check
python -m unittest discover -v
```

* Five independent searches target V8’s full policy with opponent updates. The last two start from `v7-response-1` and `variable-0`. The V8 search writes `wide-agents.npz` with generation scores, archived policies, validation profits from the opponent’s perspective and selected parameters. The archived V7 and earlier agents are dependencies.
* [Full ladder](wide-ladder.csv) policies are V8, V9, blueprint and solve. [Adversaries](wide-attacks.csv), [replication](wide-replication.csv), [fixed sizes](wide-sweep.csv) and [sizing controls](wide-controls.csv) use V8 and V9. Scores are bot bb/100 and gains are paired V9 minus V8. Each matching NPZ stores `scores[opponent, policy, pair]` in net bb per hand. Each session starts with empty observations and updates after both legs of each pair.
* [Sizing diagnostics](wide-models.csv) record the reference V8 model’s end-of-session statistics. The [V9 report](REPORT-v9.md) includes the separate test of the highest validation scorer. Historical instructions follow.

## V8 · Learning when small bets win the pot

V8 keeps V7’s showdown and large-bet responses and learns from public folds. Use the same completed-hand observation calls shown below. Small-bet learning works with public actions alone. Keep `continuous=True` and `learn_sizing=True` to use the full model. Set `learn_folds=False` to reproduce V7.

`bots/pressure.py` counts how often an opponent folds to a bet on the first action and how often they fold to bets later on the street. It requires evidence in **both** preflop contexts, plus ordinary postflop bets. A postflop adjustment also requires evidence of postflop folds. It uses the lower Wilson bound and smooth sample-size weights. The pressure adjustment can transfer up to 89% of the policy to the smallest legal abstract raise. This is an exploit heuristic, and may exceed the historical 18% cap. It applies in small pots and leaves all responses to postflop bets to the existing policy.

### Reproduce the V8 evaluation

Run in a copy of the archive with a fresh Numba cache. `config.json` stores policy parameters and fresh deal seeds under `pressure`. Searches reuse the `live.search` and `commitment.search` candidate bounds and settings. The bundled `pressure-agents.npz` lets you skip retraining. The first command is an optional development check.

```sh
python -m eval.pressure_dev
python -m cfr.live_response --v7
python -m eval.pressure
python -m eval.pressure_check
python -m unittest discover -v
```

* Four searches target the fixed-work V7 policy, including per-pair opponent learning. Three use the standard initial policies. One starts from variable-0. `pressure-agents.npz` stores generation scores, candidate archives, validation scores and winners. Validation uses opponent profit. In the [attack matrix](pressure-attacks.csv), the original variable-0 also represents the winner of search 3. When a starting policy wins, the matrix adds its highest-scoring distinct alternative. It counts each policy once.
* The [full ladder](pressure-ladder.csv) compares V7, V8, blueprint-only and solve-only in that order. The attack matrix, [fixed sizes](pressure-sweep.csv), [controls](pressure-controls.csv) and [independent replication](pressure-replication.csv) compare V7 and V8. Values are bot winnings in bb/100. Gain is V8 minus V7 on matched deals. In each companion NPZ, `scores[opponent, policy, pair]` gives bb per hand. The separate `pressure-models` files contain end-of-session **V7** sizing diagnostics for the four primary panels.
* [The V8 evaluation report](REPORT-v8.md) covers the recovery, regressions and statistical limits. Historical instructions follow.

## V7 · Learn from revealed hands

Supply the opponent’s two **publicly shown** cards and the full board after a completed showdown. In a duplicate match, finish both legs before passing either result to the model. Each observation uses the bot’s seat in that leg.

```python
# Separate example hands. The bot is in seat 1.
bot.observe((190, -1), seat=1)  # fold
bot.observe((200, 0), seat=1, opponent_hole=(12, 25), board=(1, 2, 3, 4, 5))
```

For a fold, a muck or any hand with missing cards, omit both keyword arguments. The two-argument API updates public action statistics. The additional sizing adjustment requires revealed hands. The server must enforce card visibility. The simulator assumes both hands are revealed at every showdown. Never supply either player's hidden cards during the other player's decision.

`bots/sizing.py` records the largest eligible opponent commitment on each street, with at least 25 bb available above the prior bet. It labels that bet with equity against a random hand using only the board visible on that street. Preflop uses the card table. Postflop uses 96 fixed deck permutations. The model fits a regularized linear slope with a separate intercept per street. It tracks folds to shoves from public actions even when cards stay hidden.

If there are enough varied observations, the observed range looks weak and the slope is close to zero, V7 can increase the probability of a legal shove. The decision compares estimated shove profit with folding. It uses smoothed fold frequency and broad-range equity. A blend of up to 92% applies after V6’s sizing response. The heuristic weight represents support for this adjustment, with no statistical confidence guarantee. Identical sizing, sparse observations and strong shown hands limit the adjustment.

### Reproduce V7

Use the bundled checkpoints, original adversaries and a fresh JIT cache. The `sizing` section of config.json contains model settings and seeds. `live.search.episode_pairs` controls the number of pairs per session. Run in a copy to preserve the original result files.

```sh
python -m eval.sizing_dev
python -m eval.predictive
python -m eval.sizing_prediction
python -m unittest discover -v
```

* [Full ladder](sizing-ladder.csv) has V6, V7, V5, blueprint and solve, in that order. The [attacks](sizing-attacks.csv), [sizing sweep](sizing-sweep.csv) and [controls](sizing-controls.csv) compare V6 and V7. Gain is paired V7 minus V6. Each matching NPZ stores `scores[opponent, policy, pair]` as net bb per hand. Both legs receive the same pre-pair observations. Each 500-pair session starts with empty counters.
* [Model diagnostics](sizing-models.csv) show mean end-of-session slope, standardized strength, adjustment weight and number of labelled bets. The NPZ uses panel keys and axes opponent, session, metric. The final weight precedes the shove EV check.
* [Prediction test](sizing-prediction.csv) uses separate deals. It freezes the fitted slope halfway through each session and compares predictions on later revealed bets to a street-only average. Positive values mean smaller squared errors in equity percentage points. The NPZ stores error reduction and observation count by opponent and session.
* The [V7 report](REPORT-v7.md) covers measured results and limitations. Older releases and commands follow.

## V6 · Continuous commitment and adversarial sizing

The full bot uses the exact amount to call and the chips behind to respond to large bets. A raise from 10 bb to 95 bb costs 85 bb to call. The opponent committed 85/90 of the stack available above the previous bet. The call needs 85/190 equity at showdown before accounting for future action. V6 uses both ratios and the amount at risk. This calculation applies to off-tree bets too.

For each street and raise context, `bots/commitment.py` accumulates smoothed counts of bets at or above 21 commitment fractions, including nearby smaller raises with partial weight. It interpolates the counts for the observed size. A 9% prior with weight 18 stabilizes the estimate early in a match. An equity margin determines the mix of folding, calling and legally re-raising all-in. The weight on this response grows smoothly to 94%. As in V5, the earlier exploit adjustment's 0.18 limit applies to that adjustment alone. The model uses the existing history checkpoint.

To reproduce the experiments in a copy of the archive, run the following from the project root. The bundled agents let you skip training. Use a fresh Numba cache as described above.

```sh
python -m cfr.live_response --commitment
python -m eval.commitment
python -m eval.commit_check
python -m unittest discover -v
```

* The `commitment` section of config.json gives the model constants, sizing search bounds, deal seeds and sweep fractions. Search shares the population and session settings in `live.search`. Each of three searches adds seven parameters to the earlier sixteen. In order they control preflop and postflop value sizing, hand strength and session progress effects, uniform sizing noise, bluff size and bluff frequency. The engine rounds and clips commitments to legal actions.
* `commit-agents.npz` stores the candidate archive, validation scores, generation scores and selected agents. All training hands use mode 2 with fixed work and opponent updates. Validation selects the highest opponent return per search. A separate [replication](commit-replication.csv) evaluates the highest validation return across the three searches.
* The [ladder](commit-ladder.csv), [trained opponents](commit-attacks.csv), [sizing sweep](commit-sweep.csv) and replication all report the bot's net bb/100. Each matching NPZ contains `scores[opponent, policy, pair]` in bb per hand. Policies are V5 and V6, followed by blueprint and solve on the ladder. The paired gain is V6 minus V5. Each 500-pair session resets the model. Both hands finish before updates. The sweep varies only the value-bet fraction in the original near-all-in opponent.
* The results and limitations appear in [the sixth evaluation](REPORT-v6.md). Historical replay instructions follow.

## V5 · Training against the live solver

Version 5 keeps history.npz and adds a separate estimate of how often the opponent goes all-in when a shove would cost the bot at least 25 bb to call. The model distinguishes street and re-raises. In mode 2, after the existing exploit adjustment, the bot blends 94% of the new fold/call decision with 6% of the previous policy at those nodes. **The 0.18 cap on the earlier adjustment does not bound this final blend.** Near-all-in bets that leave raising open still go through the regular solver. See [the fifth evaluation](REPORT-v5.md) for a measured weakness there.

Run from a copy of the supplied archive to preserve the original evidence. Training and evaluation read the live section of config.json. The first search targets v4. The second targets v5. Skip both searches and the optional development check to replay evaluation with the bundled agents.

```sh
python -m cfr.live_response
python -m eval.live_dev
python -m cfr.live_response --challenger
python -m eval.live_ladder
python -m eval.live_feedback
python -m eval.live_restricted
python -m eval.arena_probe --fresh
python -m unittest discover -v
```

* Each adversary is scored by realized profit against the full mode 2 strategy with fixed work. The training loop in eval/live.py updates public counters after each seat-swapped pair. A session lasts 500 pairs and starts with empty statistics. Both legs use the same pre-pair observations. To reproduce this in a server, call observe twice after both hands have ended, once for each history with the bot's corresponding seat. For ordinary play call observe after every hand.
* live-agents-0.npz and live-agents-1.npz contain selected parameters, archived policies, generation scores and validation scores. The [attack matrix](live-attacks.csv) labels agents by training target and replicate. All six agents share test deals. Their results are correlated.
* The [ladder](live-ladder.csv) and attack matrix give **bot** winnings. In each matching NPZ file, scores are indexed by opponent, policy and duplicate pair, in bb per hand. Policy order is v4, v5, then blueprint and solve for the ladder only. Gain is paired v5 minus v4. Use the 200 session means for uncertainty.
* [Effect of learning](live-feedback.csv) replays all six adversaries and three unseen opponents with mode 2 and fixed prior statistics. It keeps opponent feedback active on the other side. The paired gain is updating minus frozen. Run this after generating the ladder and attack matrix.
* [Restricted responses](live-restricted.csv) give **opponent** winnings. The NPZ contains independent selection scores, chosen candidate indices and test scores. [Blueprint probes](live-probes.csv) separately test history.npz and the experimental arena.npz without live solving. Use `python -m eval.arena_probe --fresh --rescore` to reuse the four saved live-br policies.
* The timed public API spends its extra time on postflop range sampling. The large experiments use the same policy with a fixed sample count. Their win rates apply to that configuration. Archived v4 results and instructions follow below.

## Fourth evaluation and conditional ranges

`bots/conditioning.py` counts opportunities, bets, sizing bins and overbets by street, separately for first raises and re-raises. The preflop likelihood and postflop Monte Carlo weights use these frequencies with smoothing. In v4 the last exploit adjustment transfers at most 0.18 probability mass. The limit applies after range conditioning and solving. Keep the public history complete and call `observe` only once per finished hand. To match the duplicate evaluation, defer both observation updates until after the second leg.

To reproduce the fourth evaluation, start with the supplied history.npz and earlier tables. Run these commands in a copy to preserve the saved evidence.

```sh
python -m cfr.arena
python -m eval.arena_ladder --dev
python -m eval.arena_ladder
python -m eval.arena_restricted
python -m eval.arena_probe
python -m eval.arena_online
python -m unittest discover -v
```

Training alternates two frozen-policy response fits with two counterstrategy fits per round. The learner faces a mixture of its latest strategy and the running mean of the responses. Each round atomically replaces arena.npz. Resume with `python -m cfr.arena --resume`. The default release uses history.npz because the adversarial candidate failed its standalone checks.

* [Ladder](arena-ladder.csv) and arena-ladder.npz use opponent order random, call, raise, TAG, equity, tracker, bandit. The six policy rows are v3 blueprint, experimental blueprint, experimental solve, previous full, experimental full, and new ranges with the v3 checkpoint. **range-only** names this last row, the v4 default with the full solver and exploit adjustment. **range-gain** compares it to v3-full. **selfplay-gain** compares the experimental full bot to the v4 default. The last axis stores pair means in bb per hand. For adaptive opponents, average within independent sessions before calculating uncertainty.
* [Restricted responses](arena-restricted.csv) report the opponent's winnings. In arena-restricted.npz the scores array uses policy indices 0, 1, 3, 4 and 5 in that order. style5 stores the three full-bot replays. Response selection uses independent deals.
* [Learned responses and direct duel](arena-probes.csv) compare v3 and experimental v4 blueprints. In arena-probes.npz the scores axes are training target, replicate, tested target, pair. The four arena-br files contain the fitted policies.
* [Online stress test](arena-online.csv) starts with empty statistics and learns against the previous exploit. arena-online.npz stores previous, default and experimental scores by session and pair.
* Historical instructions below reproduce [the third evaluation](REPORT-v3.md) and earlier results. Use the supplied archive for the all-version test suite. Regenerating every test fixture from bare source requires all training and evaluation stages.

## Third evaluation and history retraining

Use the included history.npz or retrain it from blueprint.npz with `python -m cfr.history`. Each epoch atomically saves the regrets, raw average weights, regularized policy and epoch number. Resume interrupted training with `python -m cfr.history --resume`. Keep the original checkpoint as the prior. The new index combines public action information with the same private buckets used previously.

```sh
python -m eval.generalise
python -m eval.probes
python -m eval.restricted
python -m eval.duel
python -m eval.dynamics
python -m unittest discover -v
```

Use a separate copy for reproduction. The evaluation commands replace the corresponding result files. Keep evaluation.pairs equal to generalisation.episodes times generalisation.episode_pairs. Config overrides require fresh JIT caches. All evaluations use fixed work.

* generalisation.csv contains the seven-opponent ladder. generalisation.npz stores seat-averaged bb per hand indexed by opponent (random, call, raise, TAG, equity, tracker, bandit), policy (old blueprint, new blueprint, new solve, old full, new full) and duplicate pair. The routing array counts pairs using the v1 fallback. Reshape adaptive scores into sessions before statistical analysis.
* probes.csv lists learned response scores. Target 0 is the old blueprint and 1 is the retrained one. Each response file records the first index as training target and the second as replicate. probes.npz stores scores indexed by training target, replicate, evaluation target and pair.
* restricted.csv shows held-out winnings from the selected responder’s perspective. Styles 0 and 1 are TAG and equity. The remaining eight are the rows of restricted.styles in config.json plus two. restricted.npz stores evaluation scores, selection means and pilot counts in old blueprint, new blueprint, old full, new full order.
* duel.csv reports the new blueprint against the old blueprint directly. duel.npz holds pair scores. The archive includes historical reports for context.

## Reproduce the second evaluation

Run from the extracted project with the supplied tables. Use a separate copy if you want to preserve the original evidence.

```sh
python -m eval.compare --dev
python -m eval.compare
python -m eval.position
python -m unittest discover -v
```

The first command runs the TAG development sample. The second runs the full five-policy ladder, using four workers and fresh paired seeds. It writes comparison.csv and comparison.npz. The third replays all TAG deals for both full bots and checks their scores before writing position.csv. The fixed-work results use seconds=0. The timed mode draws more posterior samples, so its results can differ.

The score tensor in comparison.npz is indexed by opponent (random, call, raise, TAG, equity), strategy (blueprint, range, deep, full, previous) and pair. Each value is the seat-averaged net bb per hand. The stats array stores the shared pilot data. The range variant uses the revised preflop policy with range-weighted single-reply solving. The deep variant adds a re-raise branch, shared hero response and a next-street approximation. The full variant selects a policy using observed PFR and applies capped adjustments. The previous variant runs the original full policy in bots/legacy.py.

## Rebuild base assets and previous evaluations

Run in a separate copy to preserve the supplied checkpoint and evidence. Parameters and seeds live in config.json. Refit and retrain after changing card features, betting abstractions or state bins. Keep fraction and bin arrays sorted. The checkpoint contains no schema compatibility guard.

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
python -m unittest discover -v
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

