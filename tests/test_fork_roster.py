"""The fork's cheaper roster: off by default, on in the workflows that forecast, and billed to the donated key."""

from pathlib import Path

import pytest
import yaml

from metaculus_bot.fallback_openrouter import should_route_via_donated_key
from metaculus_bot.llm_configs import (
    FORECASTER_LLMS,
    FORK_CHEAP_FORECASTER_LLMS,
    FORK_CHEAP_ROSTER_ENABLED_ENV,
    metaculus_forecasters,
)

_WORKFLOWS = Path(__file__).resolve().parent.parent / ".github" / "workflows"
_DONATED_GRANT_USD = 100.0


def test_flag_off_keeps_upstreams_roster(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(FORK_CHEAP_ROSTER_ENABLED_ENV, raising=False)
    assert metaculus_forecasters() is FORECASTER_LLMS


def test_flag_on_uses_the_cheaper_roster(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(FORK_CHEAP_ROSTER_ENABLED_ENV, "true")
    assert metaculus_forecasters() is FORK_CHEAP_FORECASTER_LLMS


def test_every_member_bills_the_donated_key() -> None:
    assert all(should_route_via_donated_key(llm.model) for llm in FORK_CHEAP_FORECASTER_LLMS)


@pytest.mark.parametrize("name", ["run_bot_on_tournament", "test_bot", "test_bot_basic"])
def test_workflow_turns_it_on_with_an_alarm_below_the_grant(name: str) -> None:
    workflow = yaml.safe_load((_WORKFLOWS / f"{name}.yaml").read_text())
    envs = [step.get("env") or {} for job in workflow["jobs"].values() for step in job.get("steps", [])]
    env = next(e for e in envs if FORK_CHEAP_ROSTER_ENABLED_ENV in e)
    assert env[FORK_CHEAP_ROSTER_ENABLED_ENV] == "true"
    assert env["GAP_FILL_V2_ENABLED"] == "false"
    assert float(env["OPENROUTER_CREDIT_FLOOR_USD"]) < _DONATED_GRANT_USD
