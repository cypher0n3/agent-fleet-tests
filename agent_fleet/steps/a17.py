"""Steps of the skill instruction scenario (R-FLEET-002): the agent-fleet skill covers the fleet lifecycle."""

from pathlib import Path

from pytest_bdd import given, then, when

SKILL_DIR = Path(__file__).resolve().parents[3] / "agent-fleet"

# Each lifecycle topic and the text of SKILL.md that covers it.
TOPICS = {
    "setup": "run `fleet_setup_check.py` before kickoff",
    "launch and relaunch": "## Launching Agents",
    "the monitor daemon": "## Fleet Monitor Daemon",
    "the captain wake procedure": "## Captain Wake Procedure",
    "kickoff": "## Kickoff",
    "task tracking": "Update your board items with the `task-management` CLI",
    "the decision queue": "## Operator Decisions",
    "multiple harnesses": "Harness commands come from the shipped `assets/agent-harnesses.yaml`",
    "multi-repo fleets": "## Meta Repositories",
    "the quartermaster": "## Quartermaster Duties",
}


@given("the agent-fleet skill folder", target_fixture="skill_dir")
def _skill_dir():
    return SKILL_DIR


@when("I read its skill instructions", target_fixture="instructions")
def _read_instructions(skill_dir):
    return (skill_dir / "SKILL.md").read_text(encoding="utf-8")


@then("they cover setup, launch and relaunch, the monitor daemon, the captain wake procedure, kickoff, task tracking, "
      "the decision queue, multiple harnesses, multi-repo fleets, and the quartermaster")
def _topics_are_covered(instructions):
    missing = [topic for topic, marker in TOPICS.items() if marker not in instructions]
    assert not missing, f"SKILL.md does not cover: {', '.join(missing)}"
