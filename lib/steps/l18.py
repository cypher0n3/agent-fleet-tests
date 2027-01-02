"""Steps for the skill-loader scenario of features/lib/repository_and_gate.feature (R-LIB-002).

The loader runs in process. A missing sibling is the error record, not a second process.
"""

from pytest_bdd import given, then, when

from agent_fleet_lib import skill_loader
from agent_fleet_lib.errors import FleetError

_INSTALL = "install the whole suite from the repository's git address"


def _searched(tool):
    """Return the skills roots the specification searches, unresolved first."""
    unresolved = tool.absolute().parents[2]
    resolved = tool.resolve().parents[2]
    if unresolved == resolved:
        return [str(unresolved)]
    return [str(unresolved), str(resolved)]


@given("a skills root with no decision-log skill")
def given_skills_root_without_decision_log(context, tmp_path):
    """A tool file whose skills root has no decision-log skill."""
    tool = tmp_path / "skills" / "herdr" / "scripts" / "tool.py"
    tool.parent.mkdir(parents=True)
    tool.write_text("", encoding="utf-8")
    context["tool"] = tool


@when("the loader is asked for the skill decision-log")
def when_loader_asked_for_decision_log(context):
    """Ask the loader for decision-log from that tool file."""
    context["error"] = None
    try:
        skill_loader.require_skill("decision-log", context["tool"])
    except FleetError as error:
        context["error"] = error


@then("the error code is skill_missing with exit 13")
def then_skill_missing_exit_13(context):
    """The error is skill_missing and its exit status is 13."""
    error = context["error"]
    assert error is not None
    assert error.code == "skill_missing"
    assert error.exit_code == 13


@then("the subject is decision-log")
def then_subject_is_decision_log(context):
    """The missing skill is the subject."""
    assert context["error"].subject == "decision-log"


@then("the candidates list the roots searched")
def then_candidates_are_the_roots(context):
    """Candidates are the unresolved root, then the resolved root when it differs."""
    assert context["error"].candidates == _searched(context["tool"])


@then("the remedy says to install the whole suite from the repository's git address")
def then_remedy_names_the_git_address(context):
    """The remedy tells the reader to install the whole suite from the repository's git address."""
    labels = [item["label"].lower() for item in context["error"].record()["remedies"]]
    assert any(_INSTALL in label for label in labels)
