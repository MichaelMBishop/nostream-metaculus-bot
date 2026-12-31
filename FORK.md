# Fork notes

This repo is a fork of [No-Stream/nostreambot-metaculus-bot](https://github.com/No-Stream/nostreambot-metaculus-bot).
`AGENTS.md` and `docs/` are upstream's and describe upstream's deployment. This file lists what the fork
changes, and what to check when syncing.

## Fork-only changes

| Change | Where | PR |
|---|---|---|
| Secret scan reads PR commits on a private repo | `ci.yaml` | #1 |
| MiniBench cron commented out | `run_bot_on_minibench.yaml`, `tests/test_workflow_reliability.py` | #2 |
| cron-job.org dispatcher pointed at this fork | `scripts/fork_dispatch_setup.py` | #5 |
| Gap-fill v2 off in the bot workflows | `GAP_FILL_V2_ENABLED: 'false'` in six workflows | #6 |
| GitHub's own cron dropped from the tournament workflow | `run_bot_on_tournament.yaml`, `tests/test_workflow_reliability.py` | #7 |
| Blend aggregation in place of upstream's mean | see below | #11 |
| `report_status` job dropped from the tournament workflow (saves ~1,400 Actions min/month) | `run_bot_on_tournament.yaml`, `tests/test_forecast_alert_workflows.py` | #14 |
| Cheaper roster, cheaper native search, $15 credit alarm | see "Cost settings" | 2026-12-31 sync |

## Cost settings

Sized for the $100 Metaculus-donated key over a ~300-question season, so about $0.33 a question. The
estimate is $0.30 to $0.40 and is NOT measured: check `CREDIT_RUN_SUMMARY` on the first runs. Upstream's
own config cost $3.34 on its 2026-12-30 question.

- `FORK_CHEAP_ROSTER_ENABLED: 'true'`: `FORK_CHEAP_FORECASTER_LLMS` in `llm_configs.py`, that is `gpt-6.1-sol`, `claude-sonnet-5.6` and `gpt-6.1-terra`, all at
  medium effort. Upstream runs Sol, Opus 5.6 and Astra at high. All three bill the donated key.
- `NATIVE_SEARCH_MODEL: 'openai/gpt-6.1-terra'`: half Sol's price. Upstream found Terra's search output
  thinner on a two-question trial, so revert this first if research looks weak.
- `GAP_FILL_V2_ENABLED: 'false'`: upstream's Opus research loop, $1.25 of that $3.34.
- `OPENROUTER_CREDIT_FLOOR_USD: '15'`: upstream's $100 floor equals our whole grant.

The dispatcher job is paused (`enabled=False` in `scripts/fork_dispatch_setup.py`). To resume, set it to
True and run `uv run python -m scripts.fork_dispatch_setup --apply`.

## Blend aggregation

With `FORK_BLEND_AGGREGATION_ENABLED: 'true'` (set in `run_bot_on_tournament.yaml`), the bot publishes
`0.7 * median + 0.3 * mean` of the member forecasts instead of upstream's mean (the median until its 2026-12 rewrite):
- binary: per probability;
- multiple choice: per option, then clamped and renormalized;
- numeric, discrete and date: pointwise in CDF space.

With three members, that weights the low, middle and high member 0.1, 0.8 and 0.1. Mantic per-bin
questions keep upstream's mean. Unset or `'false'` restores upstream's plain mean.

The code is in `metaculus_bot/fork_aggregation.py` and `tests/test_fork_aggregation.py`. It touches
upstream code in two places:
- `aggregation_strategies.py`: the `BLEND` strategy value, and one branch in each `combine_*` function.
- `aggregation_pipeline.py`: `_base_combine_strategy` (called by `base_combine` and
  `_base_combine_fallback`) and two lines in `_numeric_combine_strategy`.

## Syncing upstream

1. `git fetch upstream`, branch off `main`, then `git merge upstream/main`.
2. Expect conflicts in three places:
   - the `GAP_FILL_V2_ENABLED` lines in the workflows;
   - the tail of `run_bot_on_tournament.yaml`, if upstream edits its `report_status` job. Keep it deleted;
   - occasionally the two blend hooks above. Upstream edits `aggregation_pipeline.py` often, usually
     inside large refactors.
3. Run the free gates. `tests/test_fork_aggregation.py` fails if a merge drops the hook, routes
   production around `_base_combine_strategy`, or loses the workflow flag.
4. After merging, check the first forecasting run's log for the blend:
   - numeric: `NUMERIC_AGGREGATE ... method=blend`;
   - binary: `STACKING base combine: binary blend of [...]`.
